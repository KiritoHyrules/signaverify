import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def leer(ruta):
    return (ROOT / ruta).read_text(encoding='utf-8')


class ContratoBootstrapTests(unittest.TestCase):
    def test_dashboard_vincula_split_al_freeze(self):
        dashboard = leer('contracts/COMMON.md').split('**Dashboard:**', 1)[1]
        dashboard = dashboard.split('\n\n', 1)[0]
        self.assertIn('`split_sha256`', dashboard)
        self.assertRegex(
            dashboard,
            re.compile(r'split_sha256.*(?:freeze|congelad)', re.IGNORECASE),
        )

    def test_publicar_no_autoriza_pedir_credenciales_en_texto(self):
        self.assertRegex(
            leer('PROMPT_BOOTSTRAP.md'),
            r'(?i)(?:no|ni)\s+solicit\w+\s+credenciales\s+en\s+texto',
        )

    def test_colab_conserva_limites_de_drive_y_sesion(self):
        colab = leer('docs/COLAB_CRISP_MLQ.md')
        for regla in (
            'No leer miles de archivos desde Drive',
            'Guardar resultados agregados',
        ):
            with self.subTest(regla=regla):
                self.assertIn(regla.casefold(), colab.casefold())
        self.assertRegex(colab, r'(?i)(?:no|ni|sin)\s+depender de variables de sesión previa')
