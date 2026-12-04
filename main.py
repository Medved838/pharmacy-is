from pharmacy_app.catalog import CatalogModule, Drug
from pharmacy_app.exceptions import PharmacyError
from pharmacy_app.logger import DebugLogger
from pharmacy_app.prescriptions import Prescription, PrescriptionModule
from pharmacy_app.reports import ReportModule
from pharmacy_app.stock import StockModule
from pharmacy_app.transport import solve_transport_problem

def seed_initial_data(catalog: CatalogModule, stock: StockModule) -> None:
    catalog.add_drug(Drug("D01", "Амоксициллин", "500 мг", 240.0, requires_prescription=True))
    catalog.add_drug(Drug("D02", "Парацетамол", "500 мг", 85.0, requires_prescription=False))
    catalog.add_drug(Drug("D03", "Ибупрофен", "200 мг", 130.0, requires_prescription=False))
    stock.receive_stock("D01", 10, 240.0, "Начальный остаток")
    stock.receive_stock("D02", 25, 85.0, "Начальный остаток")
    stock.receive_stock("D03", 15, 130.0, "Начальный остаток")

def run_cli() -> None:
    logger = DebugLogger(log_file="pharmacy_debug.log", debug=False)
    catalog = CatalogModule()
    stock = StockModule(logger=logger)
    prescriptions = PrescriptionModule(catalog=catalog, stock=stock, logger=logger)
    reports = ReportModule(catalog=catalog, stock=stock)
    seed_initial_data(catalog, stock)

    while True:
        print("\n=== ИС «АПТЕКА» (ПМ.02) ===")
        print("1. Показать справочник препаратов и остатки")
        print("2. Оформить приход препарата на склад")
        print("3. Отпустить препарат по рецепту (интеграция с расходом)")
        print("4. Сформировать отчёт по обороту и продажам")
        print("5. Рассчитать оптимальный развоз по аптекам (транспортная задача)")
        print("0. Выход")

        choice = input("Выберите действие: ").strip()
        try:
            if choice == "1":
                for row in reports.stock_report():
                    print(f"{row['drug_id']} | {row['name']} ({row['dosage']}) | Остаток: {row['balance']} шт. | Сумма: {row['stock_value']} руб.")
            elif choice == "2":
                drug_id = input("ID препарата (например, D01): ").strip()
                qty = int(input("Количество прихода: ").strip())
                drug = catalog.get_drug(drug_id)
                new_bal = stock.receive_stock(drug_id, qty, drug.price, "Приход через CLI")
                print(f"Приход оформлен. Новый остаток по {drug.name}: {new_bal} шт.")
            elif choice == "3":
                rx_id = input("Номер рецепта (например, RX-201): ").strip()
                patient = input("ФИО пациента: ").strip()
                doctor = input("ФИО врача: ").strip()
                drug_id = input("ID препарата: ").strip()
                qty = int(input("Количество: ").strip())
                rx = Prescription(rx_id, patient, doctor, drug_id, qty)
                prescriptions.fulfill_prescription(rx)
                print(f"Рецепт {rx.prescription_id} выполнен, остаток списан.")
            elif choice == "4":
                rep = reports.turnover_and_sales_report()
                print(f"Приход: {rep['incoming_qty']} шт. | Расход: {rep['outgoing_qty']} шт. | Оборот: {rep['turnover_qty']} шт. | Выручка: {rep['sales_amount']} руб.")
            elif choice == "5":
                sol = solve_transport_problem(
                    supply=[120, 80],
                    demand=[70, 60, 70],
                    costs=[[4, 6, 9], [5, 3, 7]],
                    suppliers=["Центральный склад", "Склад №2"],
                    consumers=["Аптека №1", "Аптека №2", "Аптека №3"],
                )
                for s_name, row in zip(sol.suppliers, sol.plan):
                    print(f"{s_name}: {row}")
                print(f"Минимальные затраты: {sol.total_cost} руб.")
            elif choice == "0":
                print("Завершение работы")
                break
            else:
                print("Неизвестная команда. Введите цифру от 0 до 5")
        except (PharmacyError, ValueError) as exc:
            print(f"[ОШИБКА]: {exc}")

if __name__ == "__main__":
    run_cli()