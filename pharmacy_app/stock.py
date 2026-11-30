from dataclasses import dataclass
from datetime import datetime
from pharmacy_app.exceptions import InsufficientStockError, PrescriptionValidationError
from pharmacy_app.logger import DebugLogger

@dataclass
class StockMovement:
    timestamp: str
    drug_id: str
    delta: int          # + приход, - расход
    reason: str         # например: "Поступление", "Отпуск по рецепту RX-01"
    unit_price: float

class StockModule:
    """Модуль 2: Приход и расход товаров с контролем остатков"""

    def __init__(self, logger: DebugLogger) -> None:
        self._balances: dict[str, int] = {}
        self._movements: list[StockMovement] = []
        self._logger = logger

    def receive_stock(self, drug_id: str, quantity: int, unit_price: float, reason: str = "Приход от поставщика") -> int:
        if quantity <= 0:
            raise PrescriptionValidationError("Количество прихода должно быть больше нуля")
        current = self._balances.get(drug_id, 0)
        new_balance = current + quantity
        self._balances[drug_id] = new_balance
        self._movements.append(
            StockMovement(
                timestamp=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                drug_id=drug_id,
                delta=quantity,
                reason=reason,
                unit_price=unit_price,
            )
        )
        self._logger.log("INFO", "StockModule", f"Приход {drug_id}: +{quantity}, остаток={new_balance}")
        return new_balance

    def write_off_stock(self, drug_id: str, quantity: int, unit_price: float, reason: str = "Расход") -> int:
        if quantity <= 0:
            raise PrescriptionValidationError("Количество списания должно быть больше нуля.")
        current = self._balances.get(drug_id, 0)
        self._logger.log("DEBUG", "StockModule", f"Проверка остатка {drug_id}: нужно={quantity}, доступно={current}")

        if current < quantity:
            self._logger.log(
                "ERROR",
                "StockModule",
                f"Недостаточно остатков для {drug_id}: требуется {quantity}, доступно {current}",
            )
            raise InsufficientStockError(
                f"Недостаточно остатков препарата '{drug_id}': требуется {quantity}, доступно {current}."
            )

        new_balance = current - quantity
        self._balances[drug_id] = new_balance
        self._movements.append(
            StockMovement(
                timestamp=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                drug_id=drug_id,
                delta=-quantity,
                reason=reason,
                unit_price=unit_price,
            )
        )
        self._logger.log("INFO", "StockModule", f"Списание {drug_id}: -{quantity}, остаток={new_balance}")
        return new_balance

    def get_balance(self, drug_id: str) -> int:
        return self._balances.get(drug_id, 0)

    def get_movements(self) -> list[StockMovement]:
        return list(self._movements)