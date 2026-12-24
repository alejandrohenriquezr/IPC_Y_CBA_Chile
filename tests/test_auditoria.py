"""Pruebas del registro y bloqueo de auditoría sin datos de red."""
import csv
import json
import sys
import shutil
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from _auditoria import Audit, month_range, sha256, write_report, require, main

class AuditTest(unittest.TestCase):
    def test_falla_critica_y_advertencia(self):
        with tempfile.TemporaryDirectory() as tmp:
            audit=Audit(tmp,'datos_versionados')
            audit.check('T-1','Control','critica',lambda:require(False,'dato inválido'))
            audit.check('T-2','Aviso','advertencia',lambda:require(False,'falta actualización'))
            audit.check('T-3','Control','critica',lambda:'correcto')
            report=audit.report()
            self.assertEqual(report['resumen'],{'aprobado':1,'advertencia':1,'error':1})
            self.assertFalse(report['publicacion_habilitada'])
            write_report(report,Path(tmp))
            self.assertEqual(json.loads((Path(tmp)/'auditoria.json').read_text()),report)
            with (Path(tmp)/'auditoria.csv').open(encoding='utf-8',newline='') as fh:
                self.assertEqual(len(list(csv.DictReader(fh))),3)
            self.assertIn('Publicación bloqueada',(Path(tmp)/'auditoria.html').read_text())

    def test_advertencia_no_bloquea(self):
        with tempfile.TemporaryDirectory() as tmp:
            audit=Audit(tmp,'fuentes_no_actualizadas')
            audit.check('T','Aviso','advertencia',lambda: require(False,'sin actualización'))
            self.assertTrue(audit.report()['publicacion_habilitada'])

    def test_archivos_ausentes_bloquean_salida(self):
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/'salida'
            code=main(['--raiz',tmp,'--salida',str(out)])
            self.assertEqual(code,1)
            report=json.loads((out/'auditoria.json').read_text(encoding='utf-8'))
            self.assertGreater(report['resumen']['error'],0)
            self.assertFalse(report['publicacion_habilitada'])

    def test_alteracion_de_datos_versionados_bloquea(self):
        root=Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as tmp:
            candidate=Path(tmp)
            shutil.copytree(root/'data',candidate/'data')
            shutil.copytree(root/'site',candidate/'site')
            path=candidate/'data/cba_series.json'
            cba=json.loads(path.read_text(encoding='utf-8'))
            cba['official'][0]+=1
            path.write_text(json.dumps(cba),encoding='utf-8')
            path=candidate/'data/cba_fuentes_validadas.json'
            manifest=json.loads(path.read_text(encoding='utf-8'))
            manifest['informes'][0]['sha256']='0'*64
            path.write_text(json.dumps(manifest),encoding='utf-8')
            report=Audit(candidate,'datos_versionados').run()
            results={r['regla']:r['resultado'] for r in report['controles']}
            self.assertEqual(results['PUB-02'],'error')
            self.assertEqual(results['CBA-02'],'error')
            self.assertFalse(report['publicacion_habilitada'])

    def test_periodos_y_huella(self):
        self.assertTrue(month_range(['2024-12','2025-01']))
        self.assertFalse(month_range(['2024-01','2024-03']))
        self.assertFalse(month_range(['2024-01','2024-01']))
        with tempfile.TemporaryDirectory() as tmp:
            f=Path(tmp)/'a';f.write_bytes(b'abc')
            self.assertEqual(sha256(f),'ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad')
            f.write_bytes(b'abcd')
            self.assertNotEqual(sha256(f),'ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad')

if __name__=='__main__':
    unittest.main()
