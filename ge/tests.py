import pandas as pd
from openpyxl import load_workbook
from django.test import TestCase
from ge.views_utils import (
    create_excel_output,
    get_as_of_date,
    get_fiscal_year,
    get_last_col,
    get_last_row,
    is_fye,
    sum_col,
)


class ReportManipulationTestCase(TestCase):
    # sample file, structured like a Unit report but without sums
    sample_report = "sample_files/sample_report.xlsx"
    wb = load_workbook(sample_report)
    gifts_ws = wb["Gifts"]

    def test_last_row(self):
        # Last row in sample report is 8 on non-summed columns, like Unit (A)
        self.assertEqual(get_last_row(self.gifts_ws, "A"), 8)

    def test_last_col(self):
        # Last column in sample report is S (19), and data is in row 8
        self.assertEqual(get_last_col(self.gifts_ws, 8), 19)

    def test_sum_col(self):
        # add a sum in column L (YTD Appropriation)
        sum_col(self.gifts_ws, "L")
        self.assertEqual(self.gifts_ws["L9"].value, "=SUM(L7:L8)")


class ExcelOutputTestCase(TestCase):
    @classmethod
    def setUpTestData(cls) -> None:
        # TODO: Consider simplifying / combining tests and data fixtures, now that
        # AUL, UL, and generic Unit reports are essentially the same.

        # Create DataFrames from real saved data, combining local and
        # QDB data as of 202607.
        aul_endowments_df = pd.read_csv("ge/fixtures/aul_endowments.csv")
        aul_gifts_df = pd.read_csv("ge/fixtures/aul_gifts.csv")
        ul_endowments_df = pd.read_csv("ge/fixtures/ul_endowments.csv")
        ul_gifts_df = pd.read_csv("ge/fixtures/ul_gifts.csv")
        unit_endowments_df = pd.read_csv("ge/fixtures/unit_endowments.csv")
        unit_gifts_df = pd.read_csv("ge/fixtures/unit_gifts.csv")

        # Master reports use only one set of data.
        master_df = pd.read_csv("ge/fixtures/master.csv")
        cls.master_data = (master_df, pd.DataFrame())

        # LHR 202609 has only endowments, no gifts, so use this as one-sheet.
        lhr_df = pd.read_csv("ge/fixtures/lhr_endowments.csv")
        cls.lhr_data = (lhr_df, pd.DataFrame())

        # The others use 2 sets.
        cls.aul_data = (aul_endowments_df, aul_gifts_df)
        cls.ul_data = (ul_endowments_df, ul_gifts_df)
        cls.unit_data = (unit_endowments_df, unit_gifts_df)

        # Unit values for testing.
        # "master" is lowercase deliberately, matches form and views_utils code.
        cls.unit_master = "master"
        cls.unit_ul = "UL"
        cls.unit_aul = "AUL Benedetti"
        cls.unit_generic = "Arts"
        cls.lhr_unit = "LHR"

        # Constant year/month of report for testing.
        cls.ledger_year_month = "202606"

        # Constant year/month of report for testing one-sheet.
        cls.lhr_ledger_year_month = "202609"

    def test_master_report_worksheets(self):
        result = create_excel_output(
            self.unit_master, self.ledger_year_month, self.master_data
        )
        # Only one worksheet in Master report
        self.assertEqual(len(result.sheetnames), 1)

    def test_master_report_cols(self):
        result = create_excel_output(
            self.unit_master, self.ledger_year_month, self.master_data
        )
        # Last column is "Notes" in column R
        self.assertEqual(result["G&E"]["R4"].value, "Notes")

    def test_master_report_rows(self):
        result = create_excel_output(
            self.unit_master, self.ledger_year_month, self.master_data
        )
        # 13 rows in sample data. Data starts on row 7, so we should have data
        # in rows 7-19 and not in 20.
        # Master report isn't sorted, so just check if data exists
        self.assertNotEqual(result["G&E"]["A19"].value, None)
        self.assertEqual(result["G&E"]["A20"].value, None)

    def test_unit_report_worksheets(self):
        result = create_excel_output(
            self.unit_generic, self.ledger_year_month, self.unit_data
        )
        # two worksheets in Arts report
        self.assertEqual(len(result.sheetnames), 2)

    def test_unit_report_cols(self):
        result = create_excel_output(
            self.unit_generic, self.ledger_year_month, self.unit_data
        )
        # Arts sample data has fund restriction for Endowments, but not Gifts
        # So "Fund Restriction" should be in column P for Endowments,
        # and Gifts should have "Notes" in column O
        self.assertEqual(result["Endowments"]["P4"].value, "Fund Restriction")
        self.assertEqual(result["Gifts"]["O4"].value, "Notes")

    def test_unit_report_rows(self):
        result = create_excel_output(
            self.unit_generic, self.ledger_year_month, self.unit_data
        )
        # Arts data has 1 gift and 2 endowments, starting on row 7
        self.assertEqual(result["Gifts"]["A7"].value, "Arts")
        self.assertEqual(result["Gifts"]["A8"].value, None)
        self.assertEqual(result["Endowments"]["A8"].value, "Arts")
        self.assertEqual(result["Endowments"]["A9"].value, None)

    def test_unit_report_totals(self):
        result = create_excel_output(
            self.unit_generic, self.ledger_year_month, self.unit_data
        )
        # Gifts should have totals in cols I, J, K, L. Endowments in I, J, K, L, N.
        # SUM is calculated by Excel, so just check the formulas
        self.assertEqual(result["Gifts"]["I8"].value, "=SUM(I7:I7)")
        self.assertEqual(result["Gifts"]["J8"].value, "=SUM(J7:J7)")
        self.assertEqual(result["Gifts"]["K8"].value, "=SUM(K7:K7)")
        self.assertEqual(result["Gifts"]["L8"].value, "=SUM(L7:L7)")
        self.assertEqual(result["Endowments"]["I9"].value, "=SUM(I7:I8)")
        self.assertEqual(result["Endowments"]["J9"].value, "=SUM(J7:J8)")
        self.assertEqual(result["Endowments"]["K9"].value, "=SUM(K7:K8)")
        self.assertEqual(result["Endowments"]["L9"].value, "=SUM(L7:L8)")
        self.assertEqual(result["Endowments"]["N9"].value, "=SUM(N7:N8)")

    def test_ul_report_worksheets(self):
        result = create_excel_output(self.unit_ul, self.ledger_year_month, self.ul_data)
        # two worksheets in UL report
        self.assertEqual(len(result.sheetnames), 2)

    def test_ul_report_cols(self):
        result = create_excel_output(self.unit_ul, self.ledger_year_month, self.ul_data)
        # No fund restrictions, so "Notes" should be in column P for Endowments, O for Gifts
        self.assertEqual(result["Endowments"]["P4"].value, "Notes")
        self.assertEqual(result["Gifts"]["O4"].value, "Notes")

    def test_ul_report_rows(self):
        result = create_excel_output(self.unit_ul, self.ledger_year_month, self.ul_data)
        # UL data has 1 gift and 1 endowment, starting on row 7
        self.assertEqual(result["Gifts"]["A7"].value, "UL")
        self.assertEqual(result["Gifts"]["A8"].value, None)
        self.assertEqual(result["Endowments"]["A7"].value, "UL")
        self.assertEqual(result["Endowments"]["A8"].value, None)

    def test_ul_report_totals(self):
        result = create_excel_output(self.unit_ul, self.ledger_year_month, self.ul_data)
        # Gifts should have totals in cols I, J, K, L. Endowments in I, J, K, L, N.
        # SUM is calculated by Excel, so just check the formulas
        self.assertEqual(result["Gifts"]["I8"].value, "=SUM(I7:I7)")
        self.assertEqual(result["Gifts"]["J8"].value, "=SUM(J7:J7)")
        self.assertEqual(result["Gifts"]["K8"].value, "=SUM(K7:K7)")
        self.assertEqual(result["Gifts"]["L8"].value, "=SUM(L7:L7)")
        self.assertEqual(result["Endowments"]["I8"].value, "=SUM(I7:I7)")
        self.assertEqual(result["Endowments"]["J8"].value, "=SUM(J7:J7)")
        self.assertEqual(result["Endowments"]["K8"].value, "=SUM(K7:K7)")
        self.assertEqual(result["Endowments"]["L8"].value, "=SUM(L7:L7)")
        self.assertEqual(result["Endowments"]["N8"].value, "=SUM(N7:N7)")

    def test_aul_report_worksheets(self):
        result = create_excel_output(
            self.unit_aul, self.ledger_year_month, self.aul_data
        )
        # two worksheets in AUL report
        self.assertEqual(len(result.sheetnames), 2)

    def test_aul_report_cols(self):
        result = create_excel_output(
            self.unit_aul, self.ledger_year_month, self.aul_data
        )
        # AUL sample data has fund restriction for Gifts, but not Endowments.
        # So "Fund Restriction" should be in column O for Gifts,
        # and Endowments should have "Notes" in column P
        self.assertEqual(result["Gifts"]["O4"].value, "Fund Restriction")
        self.assertEqual(result["Endowments"]["P4"].value, "Notes")

    def test_aul_report_rows(self):
        result = create_excel_output(
            self.unit_aul, self.ledger_year_month, self.aul_data
        )
        # 1 gift and 1 endowment, starting on row 7
        # Fuzzy match is used for AUL reports, against two columns.
        # For Gifts, value is in unit name (column A).
        self.assertIn("Benedetti", result["Gifts"]["A7"].value)
        # For Endowments, value is in home / unit dept but not unit
        # (which is populated here, but not relevant).
        self.assertIn("Benedetti", result["Endowments"]["B7"].value)

    def test_aul_report_totals(self):
        result = create_excel_output(
            self.unit_aul, self.ledger_year_month, self.aul_data
        )
        # Gifts should have totals in cols I, J, K, L. Endowments in I, J, K, L, N
        # SUM is calculated by Excel, so just check the formulas
        self.assertEqual(result["Gifts"]["I8"].value, "=SUM(I7:I7)")
        self.assertEqual(result["Gifts"]["J8"].value, "=SUM(J7:J7)")
        self.assertEqual(result["Gifts"]["K8"].value, "=SUM(K7:K7)")
        self.assertEqual(result["Gifts"]["L8"].value, "=SUM(L7:L7)")
        self.assertEqual(result["Endowments"]["I8"].value, "=SUM(I7:I7)")
        self.assertEqual(result["Endowments"]["J8"].value, "=SUM(J7:J7)")
        self.assertEqual(result["Endowments"]["K8"].value, "=SUM(K7:K7)")
        self.assertEqual(result["Endowments"]["L8"].value, "=SUM(L7:L7)")
        self.assertEqual(result["Endowments"]["N8"].value, "=SUM(N7:N7)")

    def test_1sheet_report_worksheets(self):
        result = create_excel_output(
            self.lhr_unit, self.lhr_ledger_year_month, self.lhr_data
        )
        # one worksheet in LHR report
        self.assertEqual(len(result.sheetnames), 1)

    def test_1sheet_report_cols(self):
        result = create_excel_output(
            self.lhr_unit, self.lhr_ledger_year_month, self.lhr_data
        )
        # No fund restrictions, so "Notes" should be in column P for Endowments
        self.assertEqual(result["Endowments"]["P4"].value, "Notes")


class DataManipulationTestCase(TestCase):
    # Tests related to data manipulation & transformation.
    def test_june_is_fye(self):
        # June reports represent fiscal year end (fye).
        ledger_year_month = "202606"
        self.assertTrue(is_fye(ledger_year_month))

    def test_not_june_is_not_fye(self):
        # June reports represent fiscal year end (fye).
        # Any of the other quarters is not fye.
        ledger_year_month_cases = ["202603", "202609", "202612"]
        for ledger_year_month in ledger_year_month_cases:
            with self.subTest(
                f"Testing {ledger_year_month}", ledger_year_month=ledger_year_month
            ):
                self.assertFalse(is_fye(ledger_year_month))

    def test_get_as_of_date(self):
        ledger_year_month = "202606"
        self.assertEqual(get_as_of_date(ledger_year_month), "as of 06/30/26")

    def test_get_fiscal_year(self):
        """
        Fiscal year date is defined as 06/30 of previous fiscal year relative to ledger_year_month value.
        For all these values, should get 06/30/26 for fiscal year
        """
        for ledger_year_month in ["202609", "202612", "202703", "202706"]:
            self.assertEqual(get_fiscal_year(ledger_year_month), "as of 06/30/26")
