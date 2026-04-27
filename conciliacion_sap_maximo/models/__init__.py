# models/__init__.py
from models.carga import Carga
from models.registro_sap import RegistroSAP
from models.registro_maximo import RegistroMaximo
from models.inconsistencia import Inconsistencia, TipoInconsistencia

__all__ = ["Carga", "RegistroSAP", "RegistroMaximo", "Inconsistencia", "TipoInconsistencia"]
