class PharmacyError(Exception):
    """Базовое исключение информационной системы аптеки"""

class InsufficientStockError(PharmacyError):
    """Выбрасывается при попытке списать больше товара, чем есть на складе"""

class PrescriptionValidationError(PharmacyError):
    """Выбрасывается при некорректных данных рецепта или нарушении условий отпуска"""