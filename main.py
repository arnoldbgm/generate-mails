import pandas as pd
from email.message import EmailMessage
from datetime import datetime
from html import escape
from pathlib import Path
import os

# ================== Config ==================
ASUNTO_BASE = "GR Pendientes de facturar - MOLY-COP ADESUR"
EXCEL_FILE = "data/reporte.xlsx"
SHEET_CORREOS = "Correos"
SHEET_REPORTE = "Reporte"
HTML_TEMPLATE = "templates/correo.html"
OUTPUT_FOLDER = "output"

# Columnas esperadas
COL_SC = "Shipping Carrier"
COL_SC_CORREOS = "Shipping_Carrier"
COL_MAIL = "Mail"

DETALLE_COLS = [
    "Tipo de flete",
    "Guia de Remisión",
    "Fecha de despacho",
    "Conductor",
    "Placa",
    "Peso",
    "Origen",
    "Destino",
    "Guia SUNAT",
]
# ============================================

def generar_saludo():
    return "Buenos días" if datetime.now().hour < 12 else "Buenas tardes"

def _validar_columnas(df: pd.DataFrame, requeridas: list, nombre: str):
    faltantes = [c for c in requeridas if c not in df.columns]
    if faltantes:
        raise ValueError(f"Faltan columnas en hoja '{nombre}': {', '.join(faltantes)}")

def _leer_excel():
    df_correos = pd.read_excel(EXCEL_FILE, sheet_name=SHEET_CORREOS)
    df_reporte = pd.read_excel(EXCEL_FILE, sheet_name=SHEET_REPORTE)

    _validar_columnas(df_correos, [COL_SC_CORREOS, COL_MAIL], SHEET_CORREOS)
    _validar_columnas(df_reporte, [COL_SC] + DETALLE_COLS, SHEET_REPORTE)

    # Normalizar claves de cruce (trim)
    df_correos[COL_SC_CORREOS] = df_correos[COL_SC_CORREOS].astype(str).str.strip()
    df_reporte[COL_SC] = df_reporte[COL_SC].astype(str).str.strip()

    # Limpieza general
    df_reporte = df_reporte.fillna("")
    df_correos = df_correos.fillna("")

    # Formato de fecha dd/mm/yyyy
    if "Fecha de despacho" in df_reporte.columns:
        def _fmt_fecha(v):
            if v == "" or pd.isna(v):
                return ""
            if isinstance(v, (pd.Timestamp, datetime)):
                return v.strftime("%d/%m/%Y")
            try:
                return pd.to_datetime(v).strftime("%d/%m/%Y")
            except Exception:
                return str(v)
        df_reporte["Fecha de despacho"] = df_reporte["Fecha de despacho"].map(_fmt_fecha)

    # Orden sugerido
    if "Guia de Remisión" in df_reporte.columns:
        df_reporte = df_reporte.sort_values(
            by=["Fecha de despacho", "Guia de Remisión"], ascending=[True, True]
        )

    return df_correos, df_reporte

def _badge_for(tipo: str) -> str:
    t = (tipo or "").strip().lower()
    # Paleta suave por tipo (email-safe)
    if "transfer" in t or "transferencia" in t:
        bg, bd = "#eef2ff", "#e5e7eb"
    elif "serv" in t:
        bg, bd = "#ecfdf5", "#d1fae5"
    elif "venta" in t:
        bg, bd = "#fff7ed", "#ffedd5"
    else:
        bg, bd = "#f1f5f9", "#e5e7eb"
    return f'<span class="badge" style="background:{bg};border:1px solid {bd}">{escape(tipo)}</span>'

def _tabla_html(grupo: pd.DataFrame) -> str:
    filas = []
    for _, row in grupo.iterrows():
        celdas = []
        for col in DETALLE_COLS:
            val = "" if pd.isna(row[col]) else str(row[col])
            if col == "Tipo de flete":
                contenido = _badge_for(val)
            else:
                contenido = escape(val)
            celdas.append(
                f'<td style="font-family:Segoe UI,Arial,sans-serif;font-size:12px;'
                f'padding:10px 8px;border-bottom:1px solid #eef2f7">{contenido}</td>'
            )
        filas.append(f"<tr>{''.join(celdas)}</tr>")
    return "".join(filas)

def _asunto(carrier: str) -> str:
    # Si prefieres fijo: return ASUNTO_BASE
    return f"{ASUNTO_BASE} – {carrier}"

def _parse_peso(val: str) -> float:
    # Convierte "33.00 TM" -> 33.00
    s = (val or "").replace("TM", "").replace("tm", "").strip()
    s = s.replace(",", ".")
    try:
        return float(s)
    except Exception:
        return 0.0

def _rango_fechas(fechas: list[str]) -> str:
    if not fechas:
        return "-"
    f = sorted(set(fechas))
    return f[0] if len(f) == 1 else f"{f[0]} – {f[-1]}"

def generar_emails():
    # Crear carpetas necesarias
    Path(OUTPUT_FOLDER).mkdir(parents=True, exist_ok=True)

    # Cargar template
    with open(HTML_TEMPLATE, "r", encoding="utf-8") as fh:
        template = fh.read()

    df_correos, df_reporte = _leer_excel()

    # Mapa de correos por carrier
    correos_map = (
        df_correos.drop_duplicates(subset=[COL_SC_CORREOS])
        .set_index(COL_SC_CORREOS)[COL_MAIL]
        .to_dict()
    )

    carriers_sin_correo = []

    for carrier, grupo in df_reporte.groupby(COL_SC, dropna=False):
        carrier_key = str(carrier).strip()
        destinatarios = correos_map.get(carrier_key, "").strip()

        if not destinatarios:
            carriers_sin_correo.append(carrier_key or "(vacío)")
            print(f"⚠️  Sin correos para carrier: {carrier_key}")
            continue

        # KPIs
        fechas = [str(v) for v in grupo["Fecha de despacho"].tolist() if str(v).strip() != ""]
        pesos = [_parse_peso(str(v)) for v in grupo["Peso"].tolist()]
        kpi_cantidad = len(grupo)
        kpi_peso_total = f"{sum(pesos):.2f} TM"
        kpi_rango_fechas = _rango_fechas(fechas)
        fecha_hoy = datetime.now().strftime("%d/%m/%Y")

        cuerpo_html = (
            template
            .replace("{{saludo}}", generar_saludo())
            .replace("{{carrier}}", escape(carrier_key))
            .replace("{{fecha_hoy}}", fecha_hoy)
            .replace("{{kpi_cantidad}}", str(kpi_cantidad))
            .replace("{{kpi_peso_total}}", kpi_peso_total)
            .replace("{{kpi_rango_fechas}}", kpi_rango_fechas)
            .replace("{{tabla_detalle}}", _tabla_html(grupo))
        )

        msg = EmailMessage()
        msg["Subject"] = _asunto(carrier_key)
        msg["To"] = destinatarios  # admite "Nombre <mail>; mail2; ..."
        msg.set_content("Su cliente no soporta HTML. Abra en Outlook.")
        msg.add_alternative(cuerpo_html, subtype="html")

        safe_name = (carrier_key or "SIN_NOMBRE").replace("\\", "-").replace("/", "-").replace(":", "-")
        filename = os.path.join(OUTPUT_FOLDER, f"{safe_name}.eml")
        with open(filename, "wb") as f:
            f.write(msg.as_bytes())
        print(f"✅ Correo generado: {filename}")

    if carriers_sin_correo:
        print("—")
        print("Carriers sin correo en hoja 'Correos':")
        for c in carriers_sin_correo:
            print(f"  • {c}")

if __name__ == "__main__":
    generar_emails()
