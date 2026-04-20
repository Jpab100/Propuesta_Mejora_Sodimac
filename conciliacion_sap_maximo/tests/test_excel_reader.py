"""
tests/test_excel_reader.py
--------------------------
Tests unitarios para el módulo utils/excel_reader.py.

Crea archivos Excel temporales en memoria y valida que la
lectura y normalización de columnas funcione correctamente.
"""

import io
import sys
import os
import unittest
from pathlib import Path

import pandas as pd
import openpyxl

# Agregar el directorio raíz al path para importar módulos del proyecto
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from utils.excel_reader import leer_excel_sap, leer_excel_maximo, _normalizar_nombre


def _crear_excel_temp(datos: list[dict], ruta: Path):
    """Crea un archivo Excel temporal con los datos proporcionados."""
    df = pd.DataFrame(datos)
    df.to_excel(ruta, index=False)


class TestNormalizarNombre(unittest.TestCase):
    def test_mayusculas_a_minusculas(self):
        self.assertEqual(_normalizar_nombre("OT"), "ot")

    def test_espacios_a_guion_bajo(self):
        self.assertEqual(_normalizar_nombre("Valor Cotizado"), "valor_cotizado")

    def test_quitar_tildes(self):
        self.assertEqual(_normalizar_nombre("Número"), "numero")

    def test_strip(self):
        self.assertEqual(_normalizar_nombre("  ot  "), "ot")


class TestLeerExcelSAP(unittest.TestCase):
    def setUp(self):
        self.tmp_dir = Path(__file__).parent / "tmp"
        self.tmp_dir.mkdir(exist_ok=True)

    def tearDown(self):
        import shutil
        shutil.rmtree(self.tmp_dir, ignore_errors=True)

    def _ruta(self, nombre: str) -> Path:
        return self.tmp_dir / nombre

    def test_lectura_correcta(self):
        datos = [
            {"OT": "OT001", "Orden": "ORD-001", "Valor Cotizado": 1000.50},
            {"OT": "OT002", "Orden": "ORD-002", "Valor Cotizado": 2500.00},
        ]
        ruta = self._ruta("sap_valido.xlsx")
        _crear_excel_temp(datos, ruta)

        df = leer_excel_sap(ruta)

        self.assertEqual(len(df), 2)
        self.assertIn("ot", df.columns)
        self.assertIn("orden", df.columns)
        self.assertIn("valor_cotizado", df.columns)

    def test_columnas_normalizadas(self):
        datos = [{"ot": "OT001", "orden": "ORD-001", "valor cotizado": "1500"}]
        ruta = self._ruta("sap_minusc.xlsx")
        _crear_excel_temp(datos, ruta)

        df = leer_excel_sap(ruta)
        self.assertEqual(df.iloc[0]["ot"], "OT001")

    def test_archivo_no_existente(self):
        with self.assertRaises(FileNotFoundError):
            leer_excel_sap(self._ruta("no_existe.xlsx"))

    def test_columnas_faltantes_lanza_error(self):
        datos = [{"OT": "OT001", "Valor Cotizado": 100}]  # Falta 'Orden'
        ruta = self._ruta("sap_incompleto.xlsx")
        _crear_excel_temp(datos, ruta)

        with self.assertRaises(ValueError):
            leer_excel_sap(ruta)

    def test_filas_nulas_se_eliminan(self):
        datos = [
            {"OT": "OT001", "Orden": "ORD-001", "Valor Cotizado": 100},
            {"OT": None,    "Orden": "ORD-002", "Valor Cotizado": 200},
        ]
        ruta = self._ruta("sap_nulos.xlsx")
        _crear_excel_temp(datos, ruta)

        df = leer_excel_sap(ruta)
        self.assertEqual(len(df), 1)  # Solo 1 fila válida

    def test_valor_no_numerico_se_elimina(self):
        datos = [
            {"OT": "OT001", "Orden": "ORD-001", "Valor Cotizado": "TEXTO"},
            {"OT": "OT002", "Orden": "ORD-002", "Valor Cotizado": 500},
        ]
        ruta = self._ruta("sap_no_numerico.xlsx")
        _crear_excel_temp(datos, ruta)

        df = leer_excel_sap(ruta)
        self.assertEqual(len(df), 1)


if __name__ == "__main__":
    unittest.main()
