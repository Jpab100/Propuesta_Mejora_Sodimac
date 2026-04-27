"""
tests/test_conciliacion.py
---------------------------
Tests unitarios para el algoritmo de conciliación.

Prueba directamente la función interna _comparar() sin necesidad
de una base de datos real (usa objetos en memoria).
"""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

# Importar función interna para pruebas unitarias directas
from controllers.conciliacion_controller import _comparar, _construir_indice
from models.inconsistencia import TipoInconsistencia


def _mock_sap(ot: str, orden: str, valor: float):
    """Crea un objeto mock que simula RegistroSAP."""
    class MockReg:
        pass
    r = MockReg()
    r.ot = ot
    r.orden = orden
    r.valor_cotizado = valor
    return r


_mock_maximo = _mock_sap  # Misma estructura


class TestConciliacion(unittest.TestCase):

    def _ejecutar(self, datos_sap: list, datos_maximo: list) -> list:
        """Helper: construye mocks y llama a _comparar."""
        sap = [_mock_sap(*d) for d in datos_sap]
        maximo = [_mock_maximo(*d) for d in datos_maximo]
        return _comparar(sap, maximo, tipos_activos=set(TipoInconsistencia))

    # ── OT Faltante ───────────────────────────────────────────────────────────

    def test_ot_faltante_en_maximo(self):
        incs = self._ejecutar(
            [("OT001", "ORD-1", 1000)],
            [],
        )
        self.assertEqual(len(incs), 1)
        self.assertEqual(incs[0].tipo_inconsistencia, TipoInconsistencia.OT_FALTANTE_EN_MAXIMO.value)
        self.assertEqual(incs[0].ot, "OT001")

    def test_ot_faltante_en_sap(self):
        incs = self._ejecutar(
            [],
            [("OT002", "ORD-1", 500)],
        )
        self.assertEqual(len(incs), 1)
        self.assertEqual(incs[0].tipo_inconsistencia, TipoInconsistencia.OT_FALTANTE_EN_SAP.value)

    # ── Orden Faltante ────────────────────────────────────────────────────────

    def test_orden_faltante_en_maximo(self):
        incs = self._ejecutar(
            [("OT001", "ORD-1", 1000), ("OT001", "ORD-2", 500)],
            [("OT001", "ORD-1", 1000)],  # ORD-2 ausente en Máximo
        )
        tipos = {i.tipo_inconsistencia for i in incs}
        self.assertIn(TipoInconsistencia.ORDEN_FALTANTE_EN_MAXIMO.value, tipos)

    def test_orden_faltante_en_sap(self):
        incs = self._ejecutar(
            [("OT001", "ORD-1", 1000)],
            [("OT001", "ORD-1", 1000), ("OT001", "ORD-3", 750)],  # ORD-3 ausente en SAP
        )
        tipos = {i.tipo_inconsistencia for i in incs}
        self.assertIn(TipoInconsistencia.ORDEN_FALTANTE_EN_SAP.value, tipos)

    # ── Valor Diferente ───────────────────────────────────────────────────────

    def test_valor_diferente(self):
        incs = self._ejecutar(
            [("OT001", "ORD-1", 1000.00)],
            [("OT001", "ORD-1", 1000.01)],
        )
        self.assertEqual(len(incs), 1)
        self.assertEqual(incs[0].tipo_inconsistencia, TipoInconsistencia.VALOR_DIFERENTE.value)
        self.assertAlmostEqual(float(incs[0].diferencia), 0.01, places=4)

    def test_valor_igual_sin_inconsistencia(self):
        incs = self._ejecutar(
            [("OT001", "ORD-1", 1000.00)],
            [("OT001", "ORD-1", 1000.00)],
        )
        self.assertEqual(len(incs), 0)

    # ── Sin inconsistencias ───────────────────────────────────────────────────

    def test_datos_identicos_sin_error(self):
        datos = [("OT001", "ORD-1", 500), ("OT002", "ORD-2", 750)]
        incs = self._ejecutar(datos, datos)
        self.assertEqual(len(incs), 0)

    # ── Múltiples inconsistencias ─────────────────────────────────────────────

    def test_multiples_tipos(self):
        incs = self._ejecutar(
            [
                ("OT001", "ORD-1", 1000),   # OT solo en SAP
                ("OT002", "ORD-1", 500),    # Valor diferente
                ("OT002", "ORD-2", 300),    # Orden no en Máximo
            ],
            [
                ("OT002", "ORD-1", 600),    # Valor diferente
                ("OT003", "ORD-1", 200),    # OT solo en Máximo
            ],
        )
        tipos = {i.tipo_inconsistencia for i in incs}
        self.assertIn(TipoInconsistencia.OT_FALTANTE_EN_MAXIMO.value, tipos)
        self.assertIn(TipoInconsistencia.OT_FALTANTE_EN_SAP.value, tipos)
        self.assertIn(TipoInconsistencia.ORDEN_FALTANTE_EN_MAXIMO.value, tipos)
        self.assertIn(TipoInconsistencia.VALOR_DIFERENTE.value, tipos)

    # ── Construcción de índice ────────────────────────────────────────────────

    def test_indice_acumula_duplicados(self):
        """Si una OT+Orden aparece 2 veces, debe acumular el valor."""
        registros = [
            _mock_sap("OT001", "ORD-1", 100),
            _mock_sap("OT001", "ORD-1", 200),
        ]
        indice = _construir_indice(registros)
        self.assertEqual(indice["OT001"]["ORD-1"], 300.0)


if __name__ == "__main__":
    unittest.main()
