#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
HR Database XML Export Script (без живо свързване)
Извлича данни от SQL дъмп файл и генерира XML
"""

import xml.etree.ElementTree as ET
from xml.dom import minidom
import re
from datetime import datetime

def extract_employees_from_sql(sql_file):
    """Извлича INSERT INTO данни от SQL файл"""
    with open(sql_file, 'r', encoding='latin1') as f:
        content = f.read()
    
    # Намиране на INSERT INTO employees блока
    pattern = r"INSERT INTO `employees`[^;]+VALUES\s*(.+?)(?=;)"
    matches = re.findall(pattern, content, re.DOTALL | re.IGNORECASE)
    
    rows_data = []
    if matches:
        values_str = matches[0]
        # Намиране на всички редове (разделени с запетая на ново ниво)
        # Разбиране на структурата на VALUES
        rows = re.findall(r"\('([^']*)',\s*'([^']*)',\s*'([^']*)',\s*'([^']*)',\s*'([^']*)',\s*'([^']*)',\s*'([^']*)',\s*'([^']*)',\s*'([^']*)',\s*'([^']*)',\s*'([^']*)'\)", values_str)
        rows_data = rows[:10]  # Първи 10 записа
    
    return rows_data

def extract_column_info_from_sql(sql_file):
    """Извлича информация за колоните от CREATE TABLE"""
    with open(sql_file, 'r', encoding='latin1') as f:
        content = f.read()
    
    # Намиране на CREATE TABLE employees
    pattern = r"CREATE TABLE[^`]*`employees`\s*\((.*?)\)\s*ENGINE"
    matches = re.findall(pattern, content, re.DOTALL | re.IGNORECASE)
    
    columns = []
    if matches:
        table_def = matches[0]
        # Извличане на имена на колони
        col_pattern = r"`(\w+)`\s+\w+"
        columns = re.findall(col_pattern, table_def)
    
    return columns

def create_xml_from_data(rows, columns):
    """Създава XML от извлечени данни"""
    
    # Валидни колони (според CREATE TABLE)
    valid_columns = ['EMPLOYEE_ID', 'FIRST_NAME', 'LAST_NAME', 'EMAIL', 'PHONE_NUMBER', 
                     'HIRE_DATE', 'JOB_ID', 'SALARY', 'COMMISSION_PCT', 'MANAGER_ID', 'DEPARTMENT_ID']
    
    # Съответствие между редоследа и колони
    column_mapping = {
        0: 'EMPLOYEE_ID',
        1: 'FIRST_NAME',
        2: 'LAST_NAME',
        3: 'EMAIL',
        4: 'PHONE_NUMBER',
        5: 'HIRE_DATE',
        6: 'JOB_ID',
        7: 'SALARY',
        8: 'COMMISSION_PCT',
        9: 'MANAGER_ID',
        10: 'DEPARTMENT_ID'
    }
    
    # Създаване на root елемент
    root = ET.Element('hr_export')
    root.set('table', 'employees')
    root.set('exportedAt', datetime.now().isoformat())
    
    # Добавяне на records
    records_element = ET.SubElement(root, 'records')
    
    # Минимални и максимални ID
    min_id = None
    max_id = None
    
    for row in rows:
        record = ET.SubElement(records_element, 'record')
        
        for i, value in enumerate(row):
            col_name = column_mapping.get(i, f'col_{i}')
            field = ET.SubElement(record, col_name.lower())
            field.text = str(value) if value else ''
            
            # Следене на min/max ID
            if i == 0:  # EMPLOYEE_ID
                emp_id = int(value) if value else 0
                if min_id is None or emp_id < min_id:
                    min_id = emp_id
                if max_id is None or emp_id > max_id:
                    max_id = emp_id
    
    # Калкулиране на контролна сума
    checksum = 0
    for row in rows:
        # Добави ID
        checksum += int(row[0]) if row[0] else 0
        # Добави дължини на текстови полета
        for i, value in enumerate(row):
            if i > 0 and value:  # Пропусни ID-то (вече го добавихме)
                checksum += len(str(value))
    
    # Control секция
    control = ET.SubElement(root, 'control')
    ET.SubElement(control, 'rowCount').text = str(len(rows))
    ET.SubElement(control, 'columnCount').text = str(len(valid_columns))
    ET.SubElement(control, 'minId').text = str(min_id)
    ET.SubElement(control, 'maxId').text = str(max_id)
    ET.SubElement(control, 'checksumAlgorithm').text = 'Sum of IDs + String lengths of all text fields'
    ET.SubElement(control, 'checksum').text = str(checksum)
    
    return root, len(rows), len(valid_columns), min_id, max_id, checksum

def save_xml(root, output_file):
    """Запис на XML файл с DTD референция"""
    xml_str = minidom.parseString(ET.tostring(root)).toprettyxml(indent='  ')
    # Премахване на празни редове и XML декларация добавяне ръчно
    xml_lines = [line for line in xml_str.split('\n') if line.strip() and not line.strip().startswith('<?xml')]
    # Добавяне на XML декларация и DTD референция
    xml_str = '<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE hr_export SYSTEM "hr_export.dtd">\n' + '\n'.join(xml_lines)
    
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(xml_str)

def main():
    sql_file = 'db_HR.sql'
    output_file = 'hr_export.xml'
    
    try:
        print(f"📖 Четене на SQL файл: {sql_file}")
        rows = extract_employees_from_sql(sql_file)
        
        if not rows:
            print("✗ Не са намерени данни за employees")
            return
        
        print(f"✓ Извлечени {len(rows)} записа")
        
        columns = extract_column_info_from_sql(sql_file)
        print(f"✓ Намерени колони: {', '.join(columns) if columns else 'прямо картографирани'}")
        
        # Създаване на XML
        root, row_count, col_count, min_id, max_id, checksum = create_xml_from_data(rows, columns)
        
        # Запис
        save_xml(root, output_file)
        
        print(f"\n✓ XML файл успешно създаден: {output_file}\n")
        print(f"📊 Контролни стойности:")
        print(f"  └─ Брой записи (rowCount): {row_count}")
        print(f"  └─ Брой колони (columnCount): {col_count}")
        print(f"  └─ Min ID (minId): {min_id}")
        print(f"  └─ Max ID (maxId): {max_id}")
        print(f"  └─ Алгоритъм: Sum of IDs + String lengths")
        print(f"  └─ Checksum: {checksum}")
        
    except Exception as e:
        print(f"✗ Грешка: {e}")
        import traceback
        traceback.print_exc()

if __name__ == '__main__':
    main()
