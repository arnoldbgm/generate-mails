---
repository:
  name: eml_sender
  kind: local
  path: D:\Programacion\Personal\Python\eml_sender
generated:
  timestamp: 2025-10-23T02:39:54.791Z
  tool: FlatRepo v2.2.1
statistics:
  totalFiles: 3
  totalLines: 116
  languages:
    html: 1
  fileTypes:
    .txt: 1
    .py: 1
    .html: 1
  binaryFiles: 1
  totalBytes: 3319
directory_tree: |-
  .
  ├── main.py
  ├── requirements.txt
  └── templates\correo.html
---

===  requirements.txt
```
et_xmlfile==2.0.0
numpy==2.3.4
openpyxl==3.1.5
pandas==2.3.3
python-dateutil==2.9.0.post0
pytz==2025.2
pywin32==311
six==1.17.0
tzdata==2025.2
```
=== EOF: requirements.txt

===  main.py
```
import pandas as pd
from email.message import EmailMessage
from datetime import datetime
import os

ASUNTO = "GR Pendientes de facturar - MOLY-COP ADESUR"
EXCEL_FILE = "data/reporte.xlsx"
HTML_TEMPLATE = "templates/correo.html"
OUTPUT_FOLDER = "output"

def generar_saludo():
    hora = datetime.now().hour
    return "Buenos días" if hora < 12 else "Buenas tardes"

def cargar_datos():
    df_correos = pd.read_excel(EXCEL_FILE, sheet_name="Correos")
    df_reporte = pd.read_excel(EXCEL_FILE, sheet_name="Reporte")
    return df_correos, df_reporte

def generar_tabla_html(grupo):
    filas = ""
    for _, row in grupo.iterrows():
        filas += "<tr>"
        for col in ["Tipo de flete", "Guia de Remisión", "Fecha de despacho", "Conductor", "Placa", "Peso", "Origen", "Destino", "Guia SUNAT"]:
            filas += f"<td>{row[col]}</td>"
        filas += "</tr>"
    return filas

def generar_emails():
    df_correos, df_reporte = cargar_datos()
    with open(HTML_TEMPLATE, "r", encoding="utf-8") as file:
        template = file.read()

    for carrier, grupo in df_reporte.groupby("Shipping Carrier"):
        correo_row = df_correos[df_correos["Shipping_Carrier"] == carrier]
        if correo_row.empty:
            print(f"⚠️ No hay correos para: {carrier}")
            continue

        destinatarios = correo_row["Mail"].values[0]
        cuerpo_html = template.replace("{{saludo}}", generar_saludo())
        cuerpo_html = cuerpo_html.replace("{{tabla_detalle}}", generar_tabla_html(grupo))

        msg = EmailMessage()
        msg["Subject"] = ASUNTO
        msg["To"] = destinatarios
        msg.set_content("Tu cliente no soporta HTML. Abre en Outlook.")
        msg.add_alternative(cuerpo_html, subtype="html")

        os.makedirs(OUTPUT_FOLDER, exist_ok=True)
        filename = f"{OUTPUT_FOLDER}/{carrier.replace('/', '-')}.eml"
        with open(filename, "wb") as f:
            f.write(msg.as_bytes())
        print(f"✅ Correo generado: {filename}")

if __name__ == "__main__":
    generar_emails()
```
=== EOF: main.py

===  templates\correo.html
```html
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <style>
        table {
            width: 100%;
            border-collapse: collapse;
            font-size: 13px;
        }
        th, td {
            border: 1px solid #777;
            padding: 6px;
            text-align: left;
        }
        th {
            background-color: #f2f2f2;
            font-weight: bold;
        }
    </style>
</head>
<body>
    <p>{{saludo}} estimado(a).</p>
    <p>Adjunto las guías pendientes de facturación.</p>

    <table>
        <thead>
            <tr>
                <th>Tipo de flete</th>
                <th>Guía de Remisión</th>
                <th>Fecha de despacho</th>
                <th>Conductor</th>
                <th>Placa</th>
                <th>Peso</th>
                <th>Origen</th>
                <th>Destino</th>
                <th>Guía SUNAT</th>
            </tr>
        </thead>
        <tbody>
            {{tabla_detalle}}
        </tbody>
    </table>

    <p>Saludos.</p>
</body>
</html>
```
=== EOF: templates\correo.html

