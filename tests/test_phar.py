import tempfile
import unittest

from pharmacy_app.catalog import CatalogModule, Drug
from pharmacy_app.exceptions import InsufficientStockError, PrescriptionValidationError
from pharmacy_app.logger import DebugLogger
from pharmacy_app.prescriptions import Prescription, PrescriptionModule
from pharmacy_app.reports import ReportModule
from pharmacy_app.stock import StockModule
from pharmacy_app.transport import solve_transport_problem

class TestPharmacySystem(unittest.TestCase):
    """Тестовые наборы для контроля остатков, отчётов и интеграции модулей"""

    def setUp(self) -> None:
        self.tmp_log = tempfile.NamedTemporaryFile(delete=False, suffix=".log")
        self.tmp_log.close()
        self.logger = DebugLogger(log_file=self.tmp_log.name, debug=False)

        self.catalog = CatalogModule()
        self.stock = StockModule(logger=self.logger)
        self.prescriptions = PrescriptionModule(
            catalog=self.catalog,
            stock=self.stock,
            logger=self.logger,
        )
        self.reports = ReportModule(catalog=self.catalog, stock=self.stock)

        self.catalog.add_drug(Drug("D01", "Амоксициллин", "500 мг", 240.0, requires_prescription=True))
        self.catalog.add_drug(Drug("D02", "Парацетамол", "500 мг", 85.0, requires_prescription=False))
        self.stock.receive_stock("D01", quantity=10, unit_price=240.0, reason="Приход")

    def test_integration(self) -> None:
        """Интеграция рецептов и расхода: успешный отпуск уменьшает остаток и пишет продажу"""
        rx = Prescription("RX-01", "Иванов И.И.", "Петров П.П.", "D01", quantity=4)
        result = self.prescriptions.fulfill_prescription(rx)

        self.assertEqual(result.status, "FULFILLED")
        self.assertEqual(self.stock.get_balance("D01"), 6)
        report = self.reports.turnover_and_sales_report()
        self.assertEqual(report["outgoing_qty"], 4)
        self.assertEqual(report["sales_amount"], 960.0)

    def test_insufficient(self) -> None:
        """Контроль остатков: при нехватке товара выбрасывается ошибка, остаток не меняется"""
        rx = Prescription("RX-02", "Сидоров С.С.", "Петров П.П.", "D01", quantity=15)

        with self.assertRaises(InsufficientStockError):
            self.prescriptions.fulfill_prescription(rx)

        self.assertEqual(self.stock.get_balance("D01"), 10)
        self.assertEqual(rx.status, "FAILED")

    def test_balance(self) -> None:
        """Граничный случай: списание ровно всего доступного остатка оставляет 0"""
        rx = Prescription("RX-03", "Кравцов К.К.", "Петров П.П.", "D01", quantity=10)
        self.prescriptions.fulfill_prescription(rx)
        self.assertEqual(self.stock.get_balance("D01"), 0)

    def test_prescription(self) -> None:
        """Валидация: рецептурный препарат нельзя отпустить без указания врача"""
        rx = Prescription("RX-04", "Морозов М.М.", "   ", "D01", quantity=1)

        with self.assertRaises(PrescriptionValidationError):
            self.prescriptions.fulfill_prescription(rx)

        self.assertEqual(self.stock.get_balance("D01"), 10)

    def test_transport_problem(self) -> None:
        sol = solve_transport_problem(
            supply=[120, 80],
            demand=[70, 60, 70],
            costs=[[4, 6, 9], [5, 3, 7]],
        )
        self.assertEqual(sol.total_cost, 1050.0)
        self.assertEqual(sol.plan, [[70.0, 0.0, 50.0], [0.0, 60.0, 20.0]])
    def test_transport_problem_unb(self) -> None:
        sol = solve_transport_problem(
            supply=[150, 80],
            demand=[70, 60, 70],
            costs=[[4, 6, 9], [5, 3, 7]],
        )
        self.assertEqual(len(sol.consumers), 4)
        self.assertEqual(sol.total_cost, 1050.0)

if __name__ == "__main__":
    unittest.main()