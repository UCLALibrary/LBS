import pytds
from django.core.management.base import BaseCommand
from ge.models import GeFund
from qdb.scripts.settings import DB_SERVER, DB_DATABASE, DB_USER, DB_PASSWORD


class Command(BaseCommand):

    help = "Copies data from QDB to set the new local `GeFund.ucop_fdn_no` field."

    def handle(self, *args, **options):
        for fund in GeFund.objects.filter(active=True).order_by(
            "account", "cost_center", "fund"
        ):
            qdb_ucop_fdn_no = self.get_qdb_data(
                fund.account, fund.cost_center, fund.fund
            )
            if qdb_ucop_fdn_no in ["", "NOTFDN"]:
                ucop_fdn_no = fund.fund
            else:
                ucop_fdn_no = qdb_ucop_fdn_no

            self.stdout.write(
                f"{fund}: QDB says '{qdb_ucop_fdn_no}', using '{ucop_fdn_no}'"
            )
            fund.ucop_fdn_no = ucop_fdn_no
            fund.save()

    def get_query(self) -> str:
        return """
SELECT DISTINCT
    fun.foundatn_fund_num AS ucop_fdn_no
FROM qdb.dbo.gl_balances glb
INNER JOIN qdb.dbo.account acc
    ON glb.location_code = acc.location_code
    AND glb.account_number = acc.account_number
    AND glb.cost_center_code = acc.cost_center_code
INNER JOIN qdb.dbo.fund fun
    ON glb.location_code = fun.location_code
    AND glb.fund_number = fun.fund_number
-- Hard-coded filters first
WHERE glb.location_code = '4'
AND glb.ledger_year_month = '202609'
AND (glb.dept_code_account LIKE '54%%' OR glb.dept_code_account = '0461')
AND fun.fund_closed_flag <> 'Y'
-- Variable filters provided by caller
-- TODO: Figure out why quoting these is needed when IT SHOULD NOT BE!
AND glb.account_number = '%s'
AND glb.cost_center_code = '%s'
AND glb.fund_number = '%s'
"""

    def get_qdb_data(
        self,
        account: str,
        cost_center: str,
        fund: str,
    ) -> str:
        conn = pytds.connect(DB_SERVER, DB_DATABASE, DB_USER, DB_PASSWORD)
        # Connection and cursor are closed automatically via 'with'
        with conn:
            conn.as_dict = True
            cursor = conn.cursor()
            qdb_query = self.get_query()
            # Run query with the real parameters.
            cursor.execute(qdb_query % (account, cost_center, fund))
            # This query should only return one row at most.
            rows = cursor.fetchall()
            if rows:
                # Checked and confirmed no active funds return multiple values.
                return rows[0]["ucop_fdn_no"].strip()
            else:
                return ""
