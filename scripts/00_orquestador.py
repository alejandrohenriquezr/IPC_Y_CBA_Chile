"""Orquesta sobre copia aislada; promueve artefactos únicamente tras validar."""
import argparse, subprocess, sys, tempfile, shutil, os, uuid
from pathlib import Path
from _auditoria import Audit, git_version, require, write_report
ROOT=Path(__file__).resolve().parents[1]
FILES=['data/ipc_fuente.xlsx','data/ipc_cba_actualizado.xlsx','data/cba_series.json',
       'data/cba_fuentes_validadas.json','site/index.html','site/datos/ipc_cba_actualizado.xlsx','site/datos/estado_actualizacion.json','data/estado_actualizacion.json',
       'site/auditoria/auditoria.html','site/auditoria/auditoria.json','site/auditoria/auditoria.csv']
def main():
    p=argparse.ArgumentParser();p.add_argument('--actualizar',action='store_true');args=p.parse_args()
    # Copia separada: ninguna etapa puede escribir en los artefactos publicados.
    with tempfile.TemporaryDirectory(prefix='cba-ipc-stage-') as td:
        root=Path(td)/'repo'
        shutil.copytree(ROOT,root,ignore=shutil.ignore_patterns('__pycache__','.git','auditoria-intentos'))
        stages=['01_descargar_fuentes.py','02_actualizar_excel.py','02b_actualizar_incidencias.py','03_generar_html.py','04_validar.py']
        env = dict(os.environ, AUDIT_CODE_SHA=git_version(ROOT))
        # No confundir el informe copiado de una edición previa con el intento actual.
        shutil.rmtree(root/'site/auditoria',ignore_errors=True)
        for name in stages:
            cmd=[sys.executable,str(root/'scripts'/name)]
            if name=='01_descargar_fuentes.py' and args.actualizar:cmd.append('--actualizar')
            if name=='04_validar.py':cmd.extend(['--modo','staging'])
            print('Ejecutando',name,flush=True)
            try:
                subprocess.run(cmd,cwd=root,check=True,env=env)
            except subprocess.CalledProcessError as exc:
                # La evidencia de errores se conserva fuera del sitio estable.
                failed=ROOT/'auditoria-intentos'/str(uuid.uuid4())
                reports=root/'site/auditoria'
                if name=='04_validar.py' and (reports/'auditoria.json').exists():
                    shutil.copytree(reports,failed)
                else:
                    audit=Audit(root,'staging')
                    audit.check('OP-02','Ejecución de etapa de procesamiento','critica',
                                lambda:require(False,f'{name}: código de salida {exc.returncode}'))
                    report=audit.report()
                    report['version_codigo']=env['AUDIT_CODE_SHA']
                    write_report(report,failed)
                raise
        # Se han validado todas las salidas antes de tocar el directorio estable.
        # La publicación remota es atómica en GitHub Pages: se despliega el artefacto completo.
        staged=[(root/p,ROOT/p) for p in FILES if (root/p).is_file()]
        staged += [(f,ROOT/'data/cba_informes'/f.name) for f in (root/'data/cba_informes').glob('*.pdf')] if (root/'data/cba_informes').is_dir() else []
        for source,target in staged:
            target.parent.mkdir(parents=True,exist_ok=True)
            tmp=target.with_name(target.name+'.new')
            shutil.copy2(source,tmp);os.replace(tmp,target)
        print('Datos validados y promovidos:',len(staged))
if __name__=='__main__':main()
