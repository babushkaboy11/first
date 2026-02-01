import sqlite3
from openpyxl import Workbook
from openpyxl.chart import BarChart, Reference, PieChart
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
import csv
import os

# Try to import reportlab for PDF
try:
    from reportlab.lib.pagesizes import letter
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
    from reportlab.lib import colors
    from reportlab.lib.styles import getSampleStyleSheet
    HAS_PDF = True
except ImportError:
    HAS_PDF = False

def export_leads_to_excel(db_path: str, output_path: str, password: str = None) -> bool:
    """
    Exports leads to Excel with charts, formatting, and password protection.
    """
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        query = "SELECT user_id, username, email, account_created_at, account_status, notes, category, source_target, follower_count FROM leads"
        cursor.execute(query)
        rows = cursor.fetchall()
        
        columns = ["ID", "Username", "Email", "Created At", "Status", "Notes", "Category", "Source", "Followers"]
        
        conn.close()
        
        # Create Excel
        wb = Workbook()
        ws = wb.active
        ws.title = "Leads Data"
        
        # 1. Write Headers with Style
        header_font = Font(bold=True, color="FFFFFF")
        header_fill = PatternFill(start_color="4F81BD", end_color="4F81BD", fill_type="solid")
        
        for col_num, column_title in enumerate(columns, 1):
            cell = ws.cell(row=1, column=col_num, value=column_title)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = Alignment(horizontal="center")
        
        # 2. Write Data
        for row_num, row_data in enumerate(rows, 2):
            for col_num, cell_value in enumerate(row_data, 1):
                ws.cell(row=row_num, column=col_num, value=cell_value)
                
        # 3. Create Table
        from openpyxl.worksheet.table import Table, TableStyleInfo
        tab = Table(displayName="LeadsTable", ref=f"A1:I{len(rows)+1}")
        style = TableStyleInfo(name="TableStyleMedium9", showFirstColumn=False,
                               showLastColumn=False, showRowStripes=True, showColumnStripes=True)
        tab.tableStyleInfo = style
        ws.add_table(tab)
        
        # 4. Add Charts (Statistics)
        # Chart 1: Categories Distribution
        # We need to count categories first, but let's just do it in Python for simplicity and write summary table
        categories = {}
        for r in rows:
            cat = r[6] or "Unknown"
            categories[cat] = categories.get(cat, 0) + 1
            
        # Write summary data to a new sheet
        ws_summary = wb.create_sheet("Statistics")
        ws_summary.append(["Category", "Count"])
        for cat, count in categories.items():
            ws_summary.append([cat, count])
            
        # Create Pie Chart
        pie = PieChart()
        pie.title = "Leads by Category"
        labels = Reference(ws_summary, min_col=1, min_row=2, max_row=len(categories)+1)
        data = Reference(ws_summary, min_col=2, min_row=1, max_row=len(categories)+1)
        pie.add_data(data, titles_from_data=True)
        pie.set_categories(labels)
        ws_summary.add_chart(pie, "D1")
        
        # Chart 2: Followers (Bar Chart of Top 10)
        # Sort by followers
        try:
            sorted_by_followers = sorted(rows, key=lambda x: int(x[8]) if x[8] else 0, reverse=True)[:10]
            ws_summary.append([]) # Spacer
            ws_summary.append(["Top 10 Accounts by Followers"])
            ws_summary.append(["Username", "Followers"])
            start_row = len(categories) + 5
            for r in sorted_by_followers:
                ws_summary.append([r[1], r[8]])
                
            bar = BarChart()
            bar.title = "Top 10 Influencers"
            cats = Reference(ws_summary, min_col=1, min_row=start_row+1, max_row=start_row+10)
            data = Reference(ws_summary, min_col=2, min_row=start_row, max_row=start_row+10)
            bar.add_data(data, titles_from_data=True)
            bar.set_categories(cats)
            ws_summary.add_chart(bar, "D20")
        except:
            pass # Skip if follower count issues

        # 5. Password Protection
        if password:
            ws.protection.sheet = True
            ws.protection.password = password
            ws.protection.enable()
            wb.security.workbookPassword = password
            
        # Save file
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        wb.save(output_path)
        return True
        
    except Exception as e:
        print(f"Excel Export error: {e}")
        import traceback
        traceback.print_exc()
        return False

def export_leads_to_csv(db_path: str, output_path: str) -> bool:
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM leads")
        rows = cursor.fetchall()
        # Get headers
        headers = [description[0] for description in cursor.description]
        conn.close()
        
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        
        with open(output_path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(headers)
            writer.writerows(rows)
            
        return True
    except Exception as e:
        print(f"CSV Export error: {e}")
        return False

def export_leads_to_pdf(db_path: str, output_path: str) -> bool:
    if not HAS_PDF:
        print("ReportLab not installed. Cannot export PDF.")
        return False
        
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT username, email, category, follower_count, account_status FROM leads LIMIT 100") # Limit for PDF readability
        rows = cursor.fetchall()
        conn.close()
        
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        
        doc = SimpleDocTemplate(output_path, pagesize=letter)
        elements = []
        
        styles = getSampleStyleSheet()
        elements.append(Paragraph("Leads Report", styles['Title']))
        elements.append(Spacer(1, 12))
        
        data = [["Username", "Email", "Category", "Followers", "Status"]] + rows
        
        t = Table(data)
        t.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ]))
        
        elements.append(t)
        doc.build(elements)
        return True
    except Exception as e:
        print(f"PDF Export error: {e}")
        return False
