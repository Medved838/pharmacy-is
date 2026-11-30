from dataclasses import dataclass
from pharmacy_app.catalog import CatalogModule
from pharmacy_app.exceptions import PrescriptionValidationError
from pharmacy_app.logger import DebugLogger
from pharmacy_app.stock import StockModule

@dataclass
class Prescription:
    prescription_id: str
    patient_name: str
    doctor_name: str
    drug_id: str
    quantity: int
    status: str = "CREATED"  # CREATED -> FULFILLED / FAILED
class PrescriptionModule:
    """Модуль 3: Рецепты и изготовление (интегрирован с CatalogModule и StockModule)"""
    def __init__(self, catalog: CatalogModule, stock: StockModule, logger: DebugLogger) -> None:
        self._catalog = catalog
        self._stock = stock
        self._logger = logger
        self._prescriptions: list[Prescription] = []
    def fulfill_prescription(self, prescription: Prescription) -> Prescription:
        self._logger.log(
            "INFO",
            "PrescriptionModule",
            f"Обработка рецепта {prescription.prescription_id} на препарат {prescription.drug_id} ({prescription.quantity} шт.)",
        )
        drug = self._catalog.get_drug(prescription.drug_id)
        if drug.requires_prescription and not prescription.doctor_name.strip():
            prescription.status = "FAILED"
            raise PrescriptionValidationError(
                f"Для рецептурного препарата '{drug.name}' необходимо указать врача"
            )
        # Интеграционный вызов расходного модуля: списание и контроль остатков
        try:
            self._stock.write_off_stock(
                drug_id=drug.drug_id,
                quantity=prescription.quantity,
                unit_price=drug.price,
                reason=f"Рецепт {prescription.prescription_id} ({prescription.patient_name})",
            )
        except Exception:
            prescription.status = "FAILED"
            self._prescriptions.append(prescription)
            raise
        prescription.status = "FULFILLED"
        self._prescriptions.append(prescription)
        self._logger.log("INFO", "PrescriptionModule", f"Рецепт {prescription.prescription_id} успешно выполнен.")
        return prescription
    def get_prescriptions(self) -> list[Prescription]:
        return list(self._prescriptions)