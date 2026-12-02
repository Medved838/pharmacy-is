from pharmacy_app.catalog import CatalogModule, Drug
from pharmacy_app.exceptions import InsufficientStockError, PrescriptionValidationError
from pharmacy_app.logger import DebugLogger
from pharmacy_app.prescriptions import Prescription, PrescriptionModule
from pharmacy_app.reports import ReportModule
from pharmacy_app.stock import StockModule

def main() -> None:
    logger = DebugLogger(log_file="pharmacy_debug.log", debug=True)
    catalog = CatalogModule()
    stock = StockModule(logger=logger)
    prescriptions = PrescriptionModule(catalog=catalog, stock=stock, logger=logger)
    reports = ReportModule(catalog=catalog, stock=stock)

    # 1. Наполняем справочник
    catalog.add_drug(Drug("D01", "Амоксициллин", "500 мг", 240.0, requires_prescription=True))
    catalog.add_drug(Drug("D02", "Парацетамол", "500 мг", 85.0, requires_prescription=False))

    # 2. Приход на склад
    stock.receive_stock("D01", quantity=10, unit_price=240.0, reason="Накладная №12")
    stock.receive_stock("D02", quantity=25, unit_price=85.0, reason="Накладная №12")

    # 3. Успешный рецепт -> списание остатков
    rx1 = Prescription("RX-101", "Иванов А.А.", "Смирнова Е.В.", "D01", quantity=4)
    prescriptions.fulfill_prescription(rx1)

    # 4. Попытка списать больше остатка -> перехватываем исключение
    rx2 = Prescription("RX-102", "Петров В.В.", "Смирнова Е.В.", "D01", quantity=20)
    try:
        prescriptions.fulfill_prescription(rx2)
    except (InsufficientStockError, PrescriptionValidationError) as exc:
        logger.log("WARN", "Demo", f"Операция отклонена корректно: {exc}")

    # 5. Выводим отчёты
    print("\n--- ОСТАТКИ НА СКЛАДЕ ---")
    for row in reports.stock_report():
        print(row)

    print("\n--- ОБОРОТ И ПРОДАЖИ ---")
    print(reports.turnover_and_sales_report())

        # 6, Транспортная задача развоза препаратов по аптечным точкам
    from pharmacy_app.transport import solve_transport_problem

    supply = [120, 80]  # Запасы на 2 складах (упаковок)
    demand = [70, 60, 70]  # Потребности 3 аптек (упаковок)
    costs = [
        [4, 6, 9],  # Стоимость доставки со Склада 1 в Аптеки 1, 2, 3
        [5, 3, 7],  # Стоимость доставки со Склада 2 в Аптеки 1, 2, 3
    ]
    sol = solve_transport_problem(
        supply=supply,
        demand=demand,
        costs=costs,
        suppliers=["Центральный склад", "Склад №2"],
        consumers=["Аптека №1", "Аптека №2", "Аптека №3"],
    )
    print("\n--- ТРАНСПОРТНАЯ ЗАДАЧА (РАЗВОЗ ПО АПТЕКАМ) ---")
    for i, s_name in enumerate(sol.suppliers):
        print(f"{s_name}: {sol.plan[i]}")
    print(f"Минимальная стоимость перевозки: {sol.total_cost} руб. (итераций: {sol.iterations})")

if __name__ == "__main__":
    main()