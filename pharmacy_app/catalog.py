from dataclasses import dataclass
from pharmacy_app.exceptions import PrescriptionValidationError

@dataclass
class Drug:
    drug_id: str
    name: str
    dosage: str
    price: float
    requires_prescription: bool = False
class CatalogModule:
    """Модуль 1: Справочник препаратов"""
    def __init__(self) -> None:
        self._drugs: dict[str, Drug] = {}
    def add_drug(self, drug: Drug) -> None:
        self._drugs[drug.drug_id] = drug
    def get_drug(self, drug_id: str) -> Drug:
        if drug_id not in self._drugs:
            raise PrescriptionValidationError(f"Препарат с ID '{drug_id}' не найден в справочнике")
        return self._drugs[drug_id]
    def list_drugs(self) -> list[Drug]:
        return list(self._drugs.values())