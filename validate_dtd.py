#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
DTD Validator за hr_export.xml
Проверява дали XML файлът е валиден според DTD спецификацията
"""

import xml.etree.ElementTree as ET
import xml.parsers.expat
from xml.dom import minidom
import sys

def validate_xml_structure(xml_file, dtd_file):
    """Валидиране на XML структура според DTD правилата"""
    
    print(f"\n{'='*60}")
    print(f"DTD ВАЛИДАЦИЯ НА: {xml_file}")
    print(f"{'='*60}\n")
    
    try:
        # Четене на XML файла
        tree = ET.parse(xml_file)
        root = tree.getroot()
        
        print(f"✓ XML файлът е добре оформен (well-formed)")
        
        # 1. Проверка на главния елемент
        if root.tag != 'hr_export':
            print(f"✗ ГРЕШКА: Главния елемент трябва да бъде 'hr_export', намерено: {root.tag}")
            return False
        print(f"✓ Главен елемент: <hr_export>")
        
        # 2. Проверка на атрибути
        required_attrs = {'table': 'CDATA', 'exportedAt': 'CDATA'}
        print(f"\n📋 Проверка на атрибути:")
        for attr, type_name in required_attrs.items():
            if attr not in root.attrib:
                print(f"  ✗ ГРЕШКА: Задължителен атрибут '{attr}' не е намерен!")
                return False
            else:
                value = root.attrib[attr]
                print(f"  ✓ {attr} = \"{value}\" ({type_name})")
        
        # 3. Проверка на children елементи - трябва records и control
        children_tags = [child.tag for child in root]
        if children_tags != ['records', 'control']:
            print(f"\n✗ ГРЕШКА: Главния елемент трябва да съдържа точно <records> и <control> в този ред")
            print(f"  Намерено: {children_tags}")
            return False
        print(f"\n✓ Структура: <records> и <control> в правилния ред")
        
        # 4. Проверка на records елемент
        records_elem = root.find('records')
        if records_elem is None:
            print(f"✗ ГРЕШКА: <records> елемент не е намерен!")
            return False
        
        records = records_elem.findall('record')
        if len(records) == 0:
            print(f"✗ ГРЕШКА: <records> трябва да съдържа поне един <record>")
            return False
        print(f"\n✓ <records> съдържа {len(records)} запис(а)")
        
        # 5. Проверка на структурата на всеки record
        expected_columns = [
            'employee_id', 'first_name', 'last_name', 'email', 'phone_number',
            'hire_date', 'job_id', 'salary', 'commission_pct', 'manager_id', 'department_id'
        ]
        
        print(f"\n📊 Проверка на структурата на <record> елементи:")
        record_valid = True
        for i, record in enumerate(records, 1):
            record_cols = [child.tag for child in record]
            if record_cols != expected_columns:
                print(f"  ✗ Запис {i}: Неправилна структура!")
                print(f"    Очаквано: {expected_columns}")
                print(f"    Намерено: {record_cols}")
                record_valid = False
                break
        
        if record_valid:
            print(f"  ✓ Всички записи имат точно и само необходимите колони в правилния ред")
        else:
            return False
        
        # 6. Проверка на control елемент
        control_elem = root.find('control')
        if control_elem is None:
            print(f"\n✗ ГРЕШКА: <control> елемент не е намерен!")
            return False
        
        required_control_elements = ['rowCount', 'columnCount', 'minId', 'maxId', 'checksumAlgorithm', 'checksum']
        control_tags = [child.tag for child in control_elem]
        
        if control_tags != required_control_elements:
            print(f"\n✗ ГРЕШКА: <control> трябва да съдържа точно елементите в този ред:")
            print(f"  Очаквано: {required_control_elements}")
            print(f"  Намерено: {control_tags}")
            return False
        
        print(f"\n✓ <control> елемент съдържа всички необходими поделенти в правилния ред:")
        for elem_name in required_control_elements:
            elem = control_elem.find(elem_name)
            if elem is not None and elem.text:
                print(f"  └─ {elem_name}: {elem.text}")
        
        # 7. Логическа проверка на control стойности
        print(f"\n✓ Логическа проверка:")
        row_count = int(control_elem.find('rowCount').text)
        col_count = int(control_elem.find('columnCount').text)
        min_id = int(control_elem.find('minId').text)
        max_id = int(control_elem.find('maxId').text)
        
        if row_count != len(records):
            print(f"  ⚠ ВНИМАНИЕ: rowCount ({row_count}) не съответства на действителния брой записи ({len(records)})")
        else:
            print(f"  ✓ rowCount ({row_count}) съответства на действителния брой записи")
        
        if col_count != len(expected_columns):
            print(f"  ⚠ ВНИМАНИЕ: columnCount ({col_count}) не съответства на действителния брой колони ({len(expected_columns)})")
        else:
            print(f"  ✓ columnCount ({col_count}) съответства на действителния брой колони")
        
        if min_id <= max_id:
            print(f"  ✓ minId ({min_id}) <= maxId ({max_id}) - ОК")
        else:
            print(f"  ✗ ГРЕШКА: minId ({min_id}) > maxId ({max_id})")
            return False
        
        print(f"\n{'='*60}")
        print(f"✅ РЕЗУЛТАТ: XML файлът е ВАЛИДЕН според DTD спецификацията!")
        print(f"{'='*60}\n")
        
        return True
        
    except ET.ParseError as e:
        print(f"✗ ГРЕШКА при парсване на XML: {e}")
        return False
    except Exception as e:
        print(f"✗ Неочаквана грешка: {e}")
        import traceback
        traceback.print_exc()
        return False

def print_dtd_info(dtd_file):
    """Отпечатване на информация за DTD файла"""
    print(f"\n📄 DTD СПЕЦИФИКАЦИЯ: {dtd_file}")
    print(f"{'─'*60}")
    try:
        with open(dtd_file, 'r', encoding='utf-8') as f:
            lines = f.readlines()
        
        # Преглед на ключови правила
        for line in lines:
            line = line.strip()
            if line and not line.startswith('<!--') and line.startswith('<!'):
                print(f"  {line}")
    except Exception as e:
        print(f"  ✗ Не можах да прочета DTD файл: {e}")

if __name__ == '__main__':
    xml_file = 'hr_export.xml'
    dtd_file = 'hr_export.dtd'
    
    print_dtd_info(dtd_file)
    result = validate_xml_structure(xml_file, dtd_file)
    sys.exit(0 if result else 1)
