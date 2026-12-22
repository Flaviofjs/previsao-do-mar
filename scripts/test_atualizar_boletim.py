"""Testes do parser do boletim. Rodar: python scripts/test_atualizar_boletim.py"""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(__file__))
from atualizar_boletim import parse, validade_utc

A861 = ("AVISO NR 861/2026 AVISO DE MAR GROSSO/MUITO GROSSO EMITIDO ÀS 1700Z - SEX - 18/DEZ/2026 "
        "ÁREA OCEÂNICA ENTRE 31.5S050.5W E 29S048W A PARTIR DE 200000Z. ONDAS DE E/NE 3.0/4.0 METROS. VÁLIDO ATÉ 202100Z.")
A864 = ("AVISO NR 864/2026 AVISO DE VENTO MUITO FORTE EMITIDO ÀS 1200Z - SÁB - 19/DEZ/2026 "
        "ÁREA OCEÂNICA ENTRE 30S030W E 30S020W A PARTIR DE 211200Z. FORÇA 8. VÁLIDO ATÉ 230600Z.")
INGLES = (" ALPHA AREA WARNING NR 861/2026 ROUGH/VERY ROUGH SEA WARNING ISSUED AT 181700 UTC DEC 2026 "
          "VALID UNTIL 202100Z. WARNING NR 863/2026 NEAR GALE WARNING")

class T(unittest.TestCase):
    def test_validade_mesmo_mes(self):
        self.assertEqual(validade_utc(A861), "2026-12-20T21:00:00+00:00")

    def test_validade_vira_ano(self):
        t = "AVISO NR 1/2026 EMITIDO ÀS 1200Z - QUA - 30/DEZ/2026 X. VÁLIDO ATÉ 020600Z"
        self.assertEqual(validade_utc(t), "2027-01-02T06:00:00+00:00")

    def test_validade_ilegivel_e_none(self):
        self.assertIsNone(validade_utc("AVISO NR 9/2026 EMITIDO ÀS 1200Z. VÁLIDO ATÉ 2021Z"))
        self.assertIsNone(validade_utc("AVISO NR 9/2026 SEM DATA. VÁLIDO ATÉ 202100Z"))

    def test_ingles_nao_vaza_no_aviso(self):
        r = parse("METAREA V ÁREA ALFA " + A861 + " ÁREA SUL OCEÂNICA " + A864 + INGLES)
        sul = r["areas"]["SUL OCEÂNICA"]
        self.assertEqual(sul["status"], "aviso")
        self.assertEqual(len(sul["avisos"]), 1)
        self.assertNotIn("WARNING", sul["avisos"][0]["texto"])
        self.assertEqual(r["areas"]["ALFA"]["avisos"][0]["valido_ate_utc"], "2026-12-20T21:00:00+00:00")
        self.assertEqual(r["areas"]["CHARLIE"]["status"], "sem_aviso")

    def test_texto_sem_aviso_reconhecido_e_nao_sei(self):
        r = parse("METAREA V página mudou de layout, avisos em outro formato")
        self.assertEqual(r["status"], "nao_sei")
        self.assertTrue(all(v["status"] == "nao_sei" for v in r["areas"].values()))

    def test_pagina_diz_que_nao_ha_aviso_e_verde(self):
        r = parse("METAREA V NÃO HÁ AVISO EM VIGOR")
        self.assertEqual(r["status"], "ok")
        self.assertEqual(r["areas"]["ALFA"]["status"], "sem_aviso")

    def test_area_fala_de_aviso_sem_formato_e_nao_sei(self):
        r = parse("METAREA V ÁREA ALFA " + A861 + " ÁREA BRAVO AVISO 999 FORMATO NOVO")
        self.assertEqual(r["areas"]["BRAVO"]["status"], "nao_sei")

    def test_sem_metarea_nao_grava(self):
        with self.assertRaises(ValueError):
            parse("página de erro")

if __name__ == "__main__":
    unittest.main(verbosity=2)
