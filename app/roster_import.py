import csv
import io
import re
from zipfile import ZipFile, BadZipFile
from email_validator import validate_email, EmailNotValidError
from openpyxl import load_workbook
COLUMNS = ['codigo','dni','nombres','apellidos','correo','estado','programa']

def validate_rows(rows):
    errors=[]; codes=set(); documents=set()
    if not rows: return ['Agrega al menos una fila.']
    if len(rows)>2000: return ['Máximo 2000 filas.']
    for number,row in enumerate(rows,1):
        if not isinstance(row,dict) or set(row)!=set(COLUMNS) or any(not isinstance(v,str) for v in row.values()):
            errors.append(f'Fila {number}: estructura inválida.');continue
        if not re.fullmatch(r'[0-9]{10}',row['codigo']):errors.append(f'Fila {number}: código de 10 dígitos.')
        if row['codigo'] in codes:errors.append(f'Fila {number}: código duplicado.')
        codes.add(row['codigo'])
        if not re.fullmatch(r'[0-9]{8,15}',row['dni']):errors.append(f'Fila {number}: DNI entre 8 y 15 dígitos.')
        if row['dni'] in documents:errors.append(f'Fila {number}: DNI duplicado.')
        documents.add(row['dni'])
        if row['estado'] not in ('AL','EG'):errors.append(f'Fila {number}: estado debe ser AL o EG.')
        for key,limit in [('nombres',100),('apellidos',180),('correo',150),('programa',255)]:
            if not row[key].strip() or len(row[key])>limit:errors.append(f'Fila {number}: completa {key} (máximo {limit}).')
        try:validate_email(row['correo'],check_deliverability=False)
        except EmailNotValidError:errors.append(f'Fila {number}: correo inválido.')
        if any(v.startswith(('=','+','-','@')) for v in row.values()):errors.append(f'Fila {number}: no se permiten fórmulas ni expresiones.')
    return errors[:100]

def read_rows(file):
    if not file:raise ValueError('Selecciona un archivo.')
    filename=file.filename.lower()
    matrix=[]
    try:
        if filename.endswith('.xlsx'):
            with ZipFile(file.stream) as archive:
                if sum(i.file_size for i in archive.infolist())>20*1024*1024:raise ValueError('Excel supera 20 MB descomprimidos.')
            file.stream.seek(0)
            book=load_workbook(file.stream,read_only=True,data_only=False,keep_links=False)
            try:
                for row in book.active.iter_rows(max_row=2002,max_col=8):matrix.append([c.value for c in row])
            finally:book.close()
        elif filename.endswith('.xls'):
            try:import xlrd
            except ImportError:raise ValueError('Instala las dependencias actualizadas para leer .xls o guarda como .xlsx.')
            book=xlrd.open_workbook(file_contents=file.read(),on_demand=True)
            try:
                sheet=book.sheet_by_index(0)
                if sheet.nrows>2001:raise ValueError('Máximo 2000 filas.')
                matrix=[sheet.row_values(i) for i in range(sheet.nrows)]
            finally:book.release_resources()
        elif filename.endswith('.csv'):
            text=file.read().decode('utf-8-sig')
            sample=text[:8192]
            delimiter=';' if sample.splitlines() and sample.splitlines()[0].count(';')>sample.splitlines()[0].count(',') else ','
            for i,row in enumerate(csv.reader(io.StringIO(text),delimiter=delimiter)):
                if i>2000:raise ValueError('Máximo 2000 filas.')
                matrix.append(row)
        else:raise ValueError('Formatos admitidos: .xlsx, .xls y .csv.')
        # Ignore empty trailing columns, but never discard additional data.
        for row in matrix:
            while len(row)>7 and (row[-1] is None or str(row[-1]).strip()==''):
                row.pop()
            if len(row)>7 and any(v is not None and str(v).strip() for v in row[7:]):
                raise ValueError('El archivo tiene columnas adicionales con datos. Usa solo: '+', '.join(COLUMNS))
        if not matrix:raise ValueError('Archivo vacío.')
        header=[str(v or '').strip().lower() for v in matrix[0]][:7]
        if header!=COLUMNS:raise ValueError('Las columnas deben ser: '+', '.join(COLUMNS))
        result=[]
        for cells in matrix[1:]:
            if not any(v is not None and str(v).strip() for v in cells):continue
            if len(result)>=2000:raise ValueError('Máximo 2000 filas.')
            if len(cells)>7 and cells[7] is not None:raise ValueError('Hay columnas adicionales.')
            values=[]
            for value in (cells+[None]*7)[:7]:
                if isinstance(value,float) and value.is_integer():value=int(value)
                values.append('' if value is None else str(value).strip())
            if any(len(v)>500 for v in values):raise ValueError('Una celda supera 500 caracteres.')
            result.append(dict(zip(COLUMNS,values)))
        if not result:raise ValueError('No hay filas de datos.')
        return result
    except (BadZipFile,UnicodeDecodeError,KeyError,IndexError,StopIteration,OSError) as error:
        raise ValueError('No se pudo leer el archivo. Comprueba su formato y columnas.') from error
