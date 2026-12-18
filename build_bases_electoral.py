#!/usr/bin/env python3
"""Agrega las bases federales de Presidencial y Senado (Querétaro, 2018 y 2024)
al Dashboard electoral a partir de las bases oficiales de G:\\Metrix\\Elecciones.

Genera en data/electoral/:
  Presidencial_2018.json   Presidencial_2024.json
  Senado_2018.json         Senado_2024.json

Cada archivo tiene una fila por sección electoral, con el mismo esquema que el
resto de bases del panel (municipio, sección, lista nominal, votos, nulos,
1er/2do/3er lugar y columnas por partido o coalición).

Las bases de Presidencial y Senado no traen candidaturas ni fotos; la vista usa
el nombre del partido o coalición en el Top 3 cuando no hay candidato.

Uso: python build_bases_electoral.py [ruta_elecciones]
     (por defecto ../Elecciones junto a esta carpeta)
"""
import csv
import json
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(AQUI, '..', 'Elecciones'))
OUT = os.path.join(AQUI, 'data', 'electoral')

COLS_2018 = {
    'PAN': 'PAN', 'PRI': 'PRI', 'PRD': 'PRD', 'PVEM': 'PVEM', 'PT': 'PT',
    'MOVIMIENTO_CIUDADANO': 'MC', 'NUEVA_ALIANZA': 'NA', 'MORENA': 'MORENA',
    'ENCUENTRO_SOCIAL': 'ES',
    'PAN_PRD_MC': 'PAN-PRD-MC', 'PAN_PRD': 'PAN-PRD', 'PAN_MC': 'PAN-MC', 'PRD_MC': 'PRD-MC',
    'PRI_PVEM_NA': 'PRI-PVEM-NA', 'PRI_PVEM': 'PRI-PVEM', 'PRI_NA': 'PRI-NA', 'PVEM_NA': 'PVEM-NA',
    'PT_MORENA_PES': 'PT-MORENA-PES', 'PT_MORENA': 'PT-MORENA', 'PT_PES': 'PT-PES',
    'MORENA_PES': 'MORENA-PES',
    'CAND_IND_01': 'CI01', 'CAND_IND_02': 'CI02',
}
COLS_2024 = {
    'PAN': 'PAN', 'PRI': 'PRI', 'PRD': 'PRD', 'PVEM': 'PVEM', 'PT': 'PT', 'MC': 'MC',
    'MORENA': 'MORENA',
    'PAN_PRI_PRD': 'PAN-PRI-PRD', 'PAN_PRI': 'PAN-PRI', 'PAN_PRD': 'PAN-PRD', 'PRI_PRD': 'PRI-PRD',
    'PVEM_PT_MORENA': 'PVEM-MORENA-PT', 'PVEM_PT': 'PVEM-PT', 'PVEM_MORENA': 'PVEM-MORENA',
    'PT_MORENA': 'MORENA-PT',
}
PARTIDOS = {
    '2018': list(COLS_2018.values()),
    '2024': list(COLS_2024.values()),
}
ANIOS = {
    '2018': {
        'presidencial': r'2018\Presidencial 18\2018_presidencial_resultados_casilla.csv',
        'senado': r'2018\Senado 18\2018_senado_resultados_casilla.csv',
        'estado_col': 'ID_ESTADO',
        'nulos_col': 'VN',
        'ln_col': 'LISTA_NOMINAL_CASILLA',
        'cols': COLS_2018,
    },
    '2024': {
        'presidencial': r'2024\Presidencial 24\2024_presidencial_resultados_casilla.csv',
        'senado': r'2024\Senado 24\2024_senado_resultados_casilla.csv',
        'estado_col': 'ID_ENTIDAD',
        'nulos_col': 'VOTOS_NULOS',
        'ln_col': 'LISTA_NOMINAL',
        'cols': COLS_2024,
    },
}
ARCHIVO_SALIDA = {
    'presidencial': 'Presidencial_{}.json',
    'senado': 'Senado_{}.json',
}
ETIQUETAS = {1: '1ER_LUGAR', 2: '2DO_LUGAR', 3: '3ER_LUGAR'}
VOTOS_LUGAR = {1: '1ERO_VOTOS', 2: '2DO_VOTOS', 3: '3RO_VOTOS'}


def num(v):
    try:
        return float(str(v).replace(',', '').strip() or 0)
    except ValueError:
        return 0.0


def cargar_municipios(anio):
    """Mapa sección -> municipio usando la base municipal ya incorporada al panel."""
    nombre = f'Ayuntamientos_{anio}.json'
    ruta = os.path.join(OUT, nombre)
    if not os.path.isfile(ruta):
        sys.exit(f'No existe {ruta}; ejecuta primero build_electoral.py')
    with open(ruta, encoding='utf-8') as f:
        filas = json.load(f)
    clave_mun = 'MUNICIPIO' if 'MUNICIPIO' in filas[0] else 'Municipio'
    mapa = {}
    for r in filas:
        sec = int(num(r.get('SECCION') if 'SECCION' in r else r.get('Seccion')))
        mapa[str(sec).zfill(4)] = str(r[clave_mun])
    return mapa


def leer_qro(ruta, estado_col):
    with open(ruta, encoding='utf-8-sig', errors='replace') as f:
        reader = csv.DictReader(f)
        for row in reader:
            if str(row.get(estado_col, '')).strip().lstrip('0') == '22':
                yield row


def construir(anio, tipo, municipios):
    cfg = ANIOS[anio]
    ruta = os.path.join(SRC, cfg[tipo])
    grupos = {}
    for row in leer_qro(ruta, cfg['estado_col']):
        sec = str(int(num(row.get('SECCION')))).zfill(4)
        g = grupos.setdefault(sec, {
            'seccion': int(sec),
            'municipio': municipios.get(sec, 'VOTO EN EL EXTRANJERO'),
            'ln': 0.0, 've': 0.0, 'nulos': 0.0,
            'votos': {p: 0.0 for p in PARTIDOS[anio]},
        })
        g['ln'] += num(row.get(cfg['ln_col']))
        g['ve'] += num(row.get('TOTAL_VOTOS_CALCULADOS'))
        g['nulos'] += num(row.get(cfg['nulos_col']))
        for origen, destino in cfg['cols'].items():
            g['votos'][destino] += num(row.get(origen))

    filas = []
    for sec in sorted(grupos, key=lambda s: int(s)):
        g = grupos[sec]
        ranking = sorted(g['votos'].items(), key=lambda kv: kv[1], reverse=True)
        fila = {
            'MUNICIPIO': g['municipio'],
            'SECCION': g['seccion'],
            'LISTA_NOMINAL': g['ln'],
            'VOTOS_EMITIDOS': g['ve'],
            'PARTICIPACION': (g['ve'] / g['ln']) if g['ln'] else 0,
        }
        for i in range(3):
            partido, votos = ranking[i] if i < len(ranking) else ('', 0)
            fila[ETIQUETAS[i + 1]] = partido
            fila[VOTOS_LUGAR[i + 1]] = votos
        for p in PARTIDOS[anio]:
            fila[p] = g['votos'][p]
        fila['NULOS'] = g['nulos']
        filas.append(fila)
    return filas


def main():
    if not os.path.isdir(SRC):
        sys.exit(f'No existe la carpeta de origen: {SRC}')
    os.makedirs(OUT, exist_ok=True)
    print(f'Origen: {SRC}')
    for anio in ('2018', '2024'):
        municipios = cargar_municipios(anio)
        for tipo in ('presidencial', 'senado'):
            filas = construir(anio, tipo, municipios)
            dst = os.path.join(OUT, ARCHIVO_SALIDA[tipo].format(anio))
            with open(dst, 'w', encoding='utf-8') as f:
                json.dump(filas, f, ensure_ascii=False, separators=(',', ':'))
            votos = sum(r['VOTOS_EMITIDOS'] for r in filas)
            especiales = [r['SECCION'] for r in filas if r['MUNICIPIO'] == 'VOTO EN EL EXTRANJERO']
            print(f'  {os.path.basename(dst)}  {len(filas)} secciones  {int(votos):,} votos'
                  + (f'  (especiales: {especiales})' if especiales else ''))


if __name__ == '__main__':
    main()
