from pharmacy_app.catalog import CatalogModule
from pharmacy_app.stock import StockModule

class ReportModule:
    """Модуль 4: Отчётность (оборот, остатки на складе, продажи за период)"""
    def __init__(self, catalog: CatalogModule, stock: StockModule) -> None:
        self._catalog = catalog
        self._stock = stock
    def stock_report(self) -> list[dict]:
        result = []
        for drug in self._catalog.list_drugs():
            qty = self._stock.get_balance(drug.drug_id)
            result.append(
                {
                    "drug_id": drug.drug_id,
                    "name": drug.name,
                    "dosage": drug.dosage,
                    "balance": qty,
                    "stock_value": round(qty * drug.price, 2),
                }
            )
        return result
    def turnover_and_sales_report(self) -> dict:
        total_incoming_qty = 0
        total_outgoing_qty = 0
        total_sales_amount = 0.0
        for m in self._stock.get_movements():
            if m.delta > 0:
                total_incoming_qty += m.delta
            else:
                sold = abs(m.delta)
                total_outgoing_qty += sold
                total_sales_amount += sold * m.unit_price
        return {
            "incoming_qty": total_incoming_qty,
            "outgoing_qty": total_outgoing_qty,
            "turnover_qty": total_incoming_qty + total_outgoing_qty,
            "sales_amount": round(total_sales_amount, 2),
        }