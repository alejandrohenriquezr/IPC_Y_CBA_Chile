"""Registra controles de calidad y evidencias de una edición IPC–CBA."""
import argparse
import csv
import hashlib
import html
import json
import math
import re
import subprocess
import uuid
from datetime import datetime, timezone
from pathlib import Path
from _excel import sheets

ROOT = Path(__file__).resolve().parents[1]
IPC_URL = 'https://www.ine.gob.cl/docs/default-source/%C3%ADndice-de-precios-al-consumidor/cuadros-estadisticos/base-anual-2023_100/series-de-tiempo/ipc-xls.xlsx'
CBA_INDEX = 'https://observatorio.ministeriodesarrollosocial.gob.cl/nueva-serie-cba-2026'
CBA_PREFIX = 'https://observatorio.ministeriodesarrollosocial.gob.cl/'
OUTPUTS = (
    'data/ipc_cba_actualizado.xlsx', 'data/cba_series.json',
    'data/estado_actualizacion.json', 'site/index.html',
    'site/datos/ipc_cba_actualizado.xlsx', 'site/datos/estado_actualizacion.json',
)

def require(condition, message):
    # No usar assert: Python -O también debe bloquear datos inválidos.
    if not condition:
        raise ValueError(message)

def sha256(path):
    digest = hashlib.sha256()
    with path.open('rb') as source:
        for block in iter(lambda: source.read(65536), b''):
            digest.update(block)
    return digest.hexdigest()

def git_version(root):
    import os
    # En staging .git no existe; el orquestador proporciona el SHA original.
    if os.getenv('AUDIT_CODE_SHA'):
        return os.environ['AUDIT_CODE_SHA']
    try:
        return subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=root,
                                       text=True, stderr=subprocess.DEVNULL).strip()
    except (OSError, subprocess.CalledProcessError):
        return os.getenv('GITHUB_SHA') or 'no disponible'

def literal(page, name):
    prefix = 'const ' + name + '='
    start = page.index(prefix) + len(prefix)
    return json.JSONDecoder().raw_decode(page[start:])[0]

def month_range(months):
    numeric = [int(m[:4])*12 + int(m[5:7])-1 for m in months]
    return bool(months) and all(re.fullmatch(r'\d{4}-(0[1-9]|1[0-2])', m) for m in months) and \
        numeric == list(range(numeric[0], numeric[-1]+1))

def artifact(root, path, role, source):
    file = root / path
    return {'archivo': path, 'rol': role, 'procedencia': source,
            'bytes': file.stat().st_size, 'sha256': sha256(file)}

class Audit:
    def __init__(self, root, mode):
        self.root = Path(root)
        self.mode = mode
        self.results = []
        self.artifacts = []
        self.details = {}
        self.ctx = {}
        self.execution_id = str(uuid.uuid4())
        self.started = datetime.now(timezone.utc).isoformat(timespec='seconds')

    def check(self, rule, description, severity, fn):
        try:
            detail = fn()
            status = 'aprobado'
        except Exception as err:
            status = 'error' if severity == 'critica' else 'advertencia'
            detail = f'{type(err).__name__}: {err}'
        self.results.append({'regla': rule, 'descripcion': description,
                             'severidad': severity, 'resultado': status, 'detalle': str(detail)})

    def rule(self, ident, desc, fn, severity='critica'):
        self.check(ident, desc, severity, fn)

    def run(self):
        root = self.root
        c = self.ctx

        def load_book():
            c['book'] = sheets(root/'data/ipc_cba_actualizado.xlsx')
            for name in ('IPC series', 'IPC incidencias', 'CBA valores', 'CBA incidencias estimadas'):
                require(name in c['book'] and len(c['book'][name]) > 1, 'Hoja ausente o vacía: ' + name)
            c['ipc'] = c['book']['IPC series']
            c['rows'] = c['ipc'][1:]
            c['months'] = [str(x) for x in c['ipc'][0][5:]]
            c['cba'] = c['book']['CBA valores'][1:]
            return f"{len(c['book'])} hojas leídas; 4 hojas analíticas"

        self.rule('EST-01', 'Existencia y lectura de hojas analíticas', load_book)

        def ipc_periods():
            m = c['months']
            require(len(c['rows']) >= 600, 'Menos de 600 categorías IPC')
            require(m[0] == '2024-01' and month_range(m), 'Períodos IPC incompletos, duplicados o desordenados')
            self.details.update(ipc_categorias=len(c['rows']), ipc_primer_mes=m[0], ipc_ultimo_mes=m[-1])
            return f"{len(c['rows'])} categorías, {len(m)} meses: {m[0]} a {m[-1]}"

        self.rule('IPC-01', 'Cobertura y continuidad mensual del IPC', ipc_periods)

        def ipc_codes():
            rows = c['rows']
            require(all(r[3] not in (None, '') and 1 <= int(r[0]) <= 5 for r in rows),
                    'Código jerárquico ausente o nivel inválido')
            ids = [(int(r[0]), str(r[3])) for r in rows]
            require(len(ids) == len(set(ids)), 'Código IPC duplicado por nivel')
            c['ids'] = set(ids)
            return f"{len(ids)} códigos únicos"

        self.rule('IPC-02', 'Unicidad de códigos jerárquicos IPC', ipc_codes)

        def links():
            n = sum(int(r[4] or 0) for r in c['rows'] if int(r[0]) == 5)
            require(n >= 55, 'Pérdida de correspondencias CBA–IPC')
            return f'{n} productos vinculados; mínimo operativo 55'

        self.rule('IPC-03', 'Cobertura mínima de correspondencias CBA–IPC', links)

        def ipc_values():
            n = len(c['months'])
            require(all(len(r[5:]) == n and all(math.isfinite(float(v)) for v in r[5:])
                        for r in c['rows']), 'Serie IPC con valores ausentes o no finitos')
            require(all(abs(float(r[5])) < 1e-8 for r in c['rows']),
                    'Referencia enero de 2024 diferente de cero')
            return f'{len(c["rows"])*n} valores finitos; referencia inicial = 0'

        self.rule('IPC-04', 'Completitud de series y referencia enero de 2024', ipc_values)

        def incidence_coverage():
            inc = c['book']['IPC incidencias']
            require(inc[0][-1] == 'Incidencia desde ene. 2024 (p.p.)',
                    'Falta incidencia desde enero de 2024')
            expected = {(level, code, month) for level, code in c['ids'] for month in c['months']}
            actual = [(int(r[0]), str(r[3]), str(r[4])) for r in inc[1:]]
            require(len(actual) == len(expected) and set(actual) == expected,
                    'Combinaciones código–mes duplicadas, ausentes o desconocidas')
            require(all(len(r) > 9 and r[9] is not None and math.isfinite(float(r[9]))
                        for r in inc[1:]), 'Incidencia desde enero de 2024 ausente o no finita')
            return f'{len(actual)} registros código–mes'

        self.rule('IPC-05', 'Cobertura de incidencias por categoría y mes', incidence_coverage)

        def incidence_closure():
            orig = sheets(root/'data/ipc_fuente.xlsx')['IPC 2023=100']
            general = {}
            for r in orig[4:]:
                if len(r)>9 and r[2] is None and str(r[7]).strip().lower()=='ipc general':
                    month = f'{int(r[0]):04d}-{int(r[1]):02d}'
                    require(month not in general, 'IPC general duplicado: '+month)
                    general[month] = float(r[9])
            base = general['2024-01']
            require(base > 0 and all(m in general for m in c['months']), 'IPC general incompleto')
            sums = {}
            for row in c['book']['IPC incidencias'][1:]:
                key = (int(row[0]), str(row[4]))
                sums[key] = sums.get(key, 0.0) + float(row[9])
            errors = []
            for month in c['months']:
                expected = 100*(general[month]/base-1)
                for level in range(1,6):
                    errors.append(abs(sums[level,month]-expected))
            max_error = max(errors)
            require(max_error <= 0.01, f'Cierre de incidencias excede 0,01 p.p.: {max_error:.8f}')
            self.details['cierre_maximo_pp'] = max_error
            return f'{len(errors)} contrastes nivel–mes; diferencia máxima {max_error:.8f} p.p.; tolerancia 0,01'

        self.rule('IPC-06', 'Cierre de incidencias frente al IPC general', incidence_closure)

        def cba_split():
            rows = c['cba']
            months = [str(r[0]) for r in rows]
            require(month_range(months), 'Meses CBA no continuos, desordenados o duplicados')
            require(all((r[1] is None)!=(r[2] is None) for r in rows), 'Valor CBA doble o ausente')
            require(all(math.isfinite(float(r[1] if r[1] is not None else r[2])) and
                        float(r[1] if r[1] is not None else r[2])>0 for r in rows),
                    'Monto CBA no positivo o no finito')
            official = [r for r in rows if r[1] is not None]
            estimated = [r for r in rows if r[2] is not None]
            require(bool(official) and estimated+official==rows, 'Tramos CBA fuera de orden o sin referencia oficial')
            require(all(m in c['months'] for m in months), 'Mes CBA no cubierto por IPC')
            c['official'], c['estimated'] = official, estimated
            self.details.update(cba_oficial_meses=len(official), cba_estimado_meses=len(estimated))
            return f'{len(official)} meses oficiales y {len(estimated)} experimentales, sin solapamiento'

        self.rule('CBA-01', 'Separación, continuidad y valores positivos de los tramos CBA', cba_split)

        def cba_provenance():
            manifest = json.loads((root/'data/cba_fuentes_validadas.json').read_text(encoding='utf-8'))
            by_month = {x['mes']:x for x in manifest['informes']}
            require(len(by_month) == len(manifest['informes']), 'Mes repetido en manifiesto')
            official = {str(r[0]): r for r in c['official']}
            require(set(by_month)==set(official), 'Mes oficial sin informe o informe sin mes oficial')
            for month, r in official.items():
                x = by_month[month]
                require(str(r[4]).startswith(CBA_PREFIX) and r[4]==x['fuente'],
                        'URL oficial no coincide: '+month)
                require(float(r[1])==float(x['valor']), 'Monto no coincide con manifiesto: '+month)
                path = f'data/cba_informes/{month}.pdf'
                evidence = artifact(root, path, 'fuente', x['fuente'])
                self.artifacts.append(evidence)
                require(evidence['sha256']==x['sha256'], 'SHA-256 del PDF no coincide: '+month)
            return f'{len(official)} PDF: hash, monto y URL coinciden con manifiesto y libro'

        self.rule('CBA-02', 'Procedencia y hash de informes ministeriales', cba_provenance)

        def cba_incidences():
            rows = c['book']['CBA incidencias estimadas'][1:]
            require(len(rows)>55 and all('no CBA oficial' in str(r[8]) for r in rows),
                    'Contribuciones no identificadas como estimación o cobertura insuficiente')
            return f'{len(rows)} registros etiquetados como no oficiales'

        self.rule('CBA-03', 'Identificación de incidencias experimentales', cba_incidences)

        def site_contract():
            page = (root/'site/index.html').read_text(encoding='utf-8')
            c['page'] = page
            tags = ['const DATA=', 'const CBA_HIST=', 'id="cbaMetric"', 'id="cbaReference"',
                    'function renderOfficial()', 'id="variation"', 'id="rankHigh"',
                    'id="rankLow"', 'function changeValue(', 'id="indicator"',
                    'const IPC_INCIDENCES=', 'const IPC_START_INCIDENCES=', 'const CBA_EXPENSES=',
                    'Elaboración propia']
            require(all(tag in page for tag in tags), 'Faltan elementos de presentación existentes')
            return f'{len(tags)} elementos verificados'

        self.rule('PUB-01', 'Contrato de presentación del sitio', site_contract)

        def site_values():
            data = literal(c['page'], 'DATA')
            expected = {(int(r[0]), str(r[3])):r[5:] for r in c['rows']}
            actual = {(int(r['l']), str(r['id'])):r['v'] for r in data['rows']}
            require(data['dates']==c['months'] and len(data['rows'])==len(expected) and actual==expected,
                    'Series IPC del HTML no coinciden con el Excel')
            stored = json.loads((root/'data/cba_series.json').read_text(encoding='utf-8'))
            embedded = literal(c['page'],'CBA_HIST')
            require(stored==embedded, 'CBA del HTML no coincide con JSON')
            require(stored['months']==[str(r[0]) for r in c['cba']] and
                    stored['official']==[r[1] for r in c['official']] and
                    stored['proxy']==[r[2] for r in c['estimated']] and
                    stored['anchor']==str(c['official'][0][0]) and
                    stored['anchor_value']==c['official'][0][1] and 'no oficial' in stored['status'],
                    'Valores, fechas, ancla o distinción de CBA no coinciden con Excel')
            require(literal(c['page'],'OFFICIAL_DATES') == [str(r[0]) for r in c['official']] and
                    literal(c['page'],'OFFICIAL_CBA') == [r[1] for r in c['official']] and
                    literal(c['page'],'OFFICIAL_URLS') == [r[4] for r in c['official']],
                    'Series oficiales en HTML no coinciden con el libro')
            return f'{len(actual)} series IPC y {len(c["cba"])} meses CBA iguales en fuentes publicadas'

        self.rule('PUB-02', 'Concordancia de IPC y CBA entre Excel, JSON y HTML', site_values)

        def site_status():
            status = json.loads((root/'data/estado_actualizacion.json').read_text(encoding='utf-8'))
            expected = {'ipc_ultimo_mes': c['months'][-1], 'ipc_primero':c['months'][0],
                        'ipc_categorias':len(c['rows']), 'cba_oficial_ultimo_mes':str(c['official'][-1][0]),
                        'cba_oficial_meses':len(c['official']), 'cba_estimado_meses':len(c['estimated'])}
            require(all(status.get(k)==v for k,v in expected.items()), 'Estado de actualización inconsistente')
            require((root/'site/datos/estado_actualizacion.json').read_bytes()==
                    (root/'data/estado_actualizacion.json').read_bytes(), 'Copias de estado no coinciden')
            require(sha256(root/'site/datos/ipc_cba_actualizado.xlsx')==
                    sha256(root/'data/ipc_cba_actualizado.xlsx'), 'Copia pública del libro no coincide')
            return f'Cobertura y copias coincidentes; datos generados {status["generado_utc"]}'

        self.rule('PUB-03', 'Estado de actualización y copias de descarga pública', site_status)

        def evidence():
            inputs = [('data/ipc_fuente.xlsx','fuente', IPC_URL),
                      ('data/cba_fuentes_validadas.json','manifiesto', CBA_INDEX)]
            for path, role, source in inputs:
                self.artifacts.append(artifact(root,path,role,source))
            for path in OUTPUTS:
                self.artifacts.append(artifact(root,path,'salida','Procesamiento IPC–CBA'))
            return f'{len(self.artifacts)} archivos registrados (SHA-256 y tamaño)'

        self.rule('TRZ-01', 'Huellas de fuentes y artefactos de salida', evidence)

        def refresh():
            require(self.mode!='fuentes_no_actualizadas',
                    'No se pudo renovar la fuente; se auditan datos previamente validados')
            return {'fuentes_actualizadas':'Procesamiento de actualización superado',
                    'staging':'Verificación previa a promover desde staging',
                    'datos_versionados':'Comprobación de datos existentes; no hubo descarga'}[self.mode]

        self.rule('OP-01', 'Circunstancia de actualización de fuentes', refresh, severity='advertencia')
        return self.report()

    def report(self):
        counts = {key:sum(r['resultado']==key for r in self.results)
                  for key in ('aprobado','advertencia','error')}
        return {'esquema':1, 'ejecucion_id':self.execution_id, 'inicio_utc':self.started,
                'fin_utc':datetime.now(timezone.utc).isoformat(timespec='seconds'),
                'version_codigo':git_version(self.root), 'modo':self.mode,
                'publicacion_habilitada':counts['error']==0, 'resumen':counts,
                'cobertura':self.details, 'controles':self.results, 'archivos':self.artifacts}

def write_report(report, directory):
    """Publicar formatos legibles y estructurados; el resultado no se modifica."""
    directory.mkdir(parents=True, exist_ok=True)
    (directory/'auditoria.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',
                                            encoding='utf-8')
    columns = ['ejecucion_id','version_codigo','fin_utc','regla','descripcion','severidad','resultado','detalle']
    with (directory/'auditoria.csv').open('w',encoding='utf-8',newline='') as fd:
        writer=csv.DictWriter(fd,fieldnames=columns)
        writer.writeheader()
        for item in report['controles']:
            writer.writerow({**{k:report[k] for k in columns[:3]}, **item})
    esc=lambda value: html.escape(str(value))
    def tr(values):
        return '<tr>'+''.join('<td>'+esc(value)+'</td>' for value in values)+'</tr>'
    rules=''.join(tr([r[k] for k in ('regla','descripcion','severidad','resultado','detalle')])
                  for r in report['controles'])
    files=''.join(tr([f[k] for k in ('archivo','rol','procedencia','bytes','sha256')])
                  for f in report['archivos'])
    coverage=''.join(tr([k,v]) for k,v in report['cobertura'].items())
    summary=report['resumen']
    title='Controles de calidad IPC y CBA'
    result='Apta para publicación según los controles ejecutados' if report['publicacion_habilitada'] else 'Publicación bloqueada'
    document=f"""<!doctype html>
<html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title><style>
body{{font:16px/1.5 system-ui,sans-serif;background:#f5f7fa;color:#1c2938;margin:0}}
main{{max-width:1180px;margin:auto;padding:30px 20px}}h1,h2{{color:#194b68}}
.summary{{background:#e2eef3;padding:16px;border-radius:8px}}
table{{border-collapse:collapse;width:100%;background:white;margin:12px 0 24px}}
td,th{{padding:9px;text-align:left;border-bottom:1px solid #dce4eb;overflow-wrap:anywhere}}
th{{background:#194b68;color:white}}.scroll{{overflow-x:auto}}a{{color:#125b85}}
</style></head><body><main><h1>{title}</h1>
<p>Registro de una ejecución del proceso de validación de datos. Permite identificar qué se verificó, con qué archivos y en qué versión del código.</p>
<div class="summary"><strong>{esc(result)}</strong><p>Aprobados: {summary['aprobado']} · Advertencias: {summary['advertencia']} · Errores: {summary['error']}</p></div>
<p>Ejecución: {esc(report['ejecucion_id'])}<br>Fecha UTC: {esc(report['fin_utc'])}<br>Versión del código: {esc(report['version_codigo'])}<br>Modo: {esc(report['modo'])}</p>
<p><a href="auditoria.json">Registro JSON</a> · <a href="auditoria.csv">Controles CSV</a></p>
<h2>Cobertura verificada</h2><table>{coverage}</table>
<h2>Controles</h2><div class="scroll"><table><thead><tr><th>ID</th><th>Regla</th><th>Severidad</th><th>Resultado</th><th>Detalle</th></tr></thead><tbody>{rules}</tbody></table></div>
<h2>Evidencias</h2><p>Los hashes identifican los archivos evaluados; no certifican por sí solos la autenticidad de la fuente.</p>
<div class="scroll"><table><thead><tr><th>Archivo</th><th>Rol</th><th>Procedencia</th><th>Bytes</th><th>SHA-256</th></tr></thead><tbody>{files}</tbody></table></div>
<p>Proyecto independiente · CBA: informes del Ministerio de Desarrollo Social y Familia; IPC: series del INE. Los importes experimentales no son cifras oficiales de la CBA. Esta auditoría documenta comprobaciones automatizadas, no una certificación externa.</p>
</main></body></html>"""
    (directory/'auditoria.html').write_text(document+'\n',encoding='utf-8')

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--raiz',type=Path,default=ROOT)
    parser.add_argument('--salida',type=Path,help='Directorio de los tres informes')
    parser.add_argument('--modo',choices=['datos_versionados','staging','fuentes_actualizadas','fuentes_no_actualizadas'],
                        default='datos_versionados')
    args=parser.parse_args(argv)
    report=Audit(args.raiz,args.modo).run()
    write_report(report,args.salida or args.raiz/'site/auditoria')
    for rule in report['controles']:
        print(f"{rule['regla']} {rule['resultado']}: {rule['detalle']}")
    print('Auditoría:',report['resumen'])
    return 0 if report['publicacion_habilitada'] else 1

if __name__=='__main__':
    raise SystemExit(main())
