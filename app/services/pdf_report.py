"""Builds the downloadable PDF farm plan."""
import os
from datetime import datetime

from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import inch

from app.config import Config

# Function to generate a PDF farm plan
def generate_pdf_plan(farm_data, schedule_data):
    """Generate a PDF with farm plan details using ReportLab"""
    try:
        # Create the directory for storing PDFs if it doesn't exist
        pdf_dir = str(Config.PDF_FOLDER)
        os.makedirs(pdf_dir, exist_ok=True)
        
        # File path for the PDF
        filename = f"{farm_data['_id']}.pdf"
        filepath = os.path.join(pdf_dir, filename)
        
        print(f"Creating PDF at: {filepath}")
        
        # Create a PDF document with larger page size for better spacing
        doc = SimpleDocTemplate(filepath, pagesize=letter, rightMargin=36, leftMargin=36, topMargin=36, bottomMargin=36)
        styles = getSampleStyleSheet()
        elements = []
        
        # Add custom styles
        title_style = styles["Heading1"]
        title_style.alignment = 1  # Center alignment
        
        subtitle_style = styles["Heading2"]
        subtitle_style.spaceAfter = 10
        subtitle_style.spaceBefore = 20
        
        section_style = styles["Heading3"]
        section_style.spaceBefore = 15
        section_style.spaceAfter = 8
        
        normal_style = styles["Normal"]
        normal_style.spaceBefore = 6
        normal_style.spaceAfter = 6
        
        # Title
        elements.append(Paragraph(f"Farm Plan: {farm_data['farm_name']}", title_style))
        elements.append(Spacer(1, 0.25*inch))
        
        # Farm Details Section
        elements.append(Paragraph("Farm Details", subtitle_style))
        
        # Create a table for farm details
        farm_detail_data = [
            ["Farm Name", farm_data['farm_name']],
            ["Grape Variety", farm_data['grape_variety']],
            ["Location", farm_data.get('location', 'Not specified')],
            ["Farm Size", f"{farm_data['length']} m × {farm_data['width']} m"],
            ["Plant Spacing", f"{farm_data['plant_spacing']['length']} m × {farm_data['plant_spacing']['width']} m"],
            ["Creation Date", farm_data.get('created_at', 'Not recorded').strftime('%B %d, %Y') if isinstance(farm_data.get('created_at'), datetime) else str(farm_data.get('created_at', 'Not recorded'))],
        ]
        
        farm_table = Table(farm_detail_data, colWidths=[1.5*inch, 4*inch])
        farm_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (0, -1), colors.lightgrey),
            ('TEXTCOLOR', (0, 0), (0, -1), colors.black),
            ('ALIGN', (0, 0), (0, -1), 'LEFT'),
            ('ALIGN', (1, 0), (1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('FONTNAME', (1, 0), (1, -1), 'Helvetica'),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
            ('TOPPADDING', (0, 0), (-1, -1), 6),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ]))
        elements.append(farm_table)
        elements.append(Spacer(1, 0.3*inch))
        
        # Schedule Section
        elements.append(Paragraph("Farming Schedule", subtitle_style))
        
        if schedule_data:
            # Basic schedule information
            schedule_basic_data = [
                ["Planting Date", schedule_data.get('planting_date', 'Not set').strftime('%B %d, %Y') if isinstance(schedule_data.get('planting_date'), datetime) else str(schedule_data.get('planting_date', 'Not set'))],
                ["End Date", schedule_data.get('end_date', 'Not set').strftime('%B %d, %Y') if isinstance(schedule_data.get('end_date'), datetime) else str(schedule_data.get('end_date', 'Not set'))],
            ]
            
            schedule_table = Table(schedule_basic_data, colWidths=[1.5*inch, 4*inch])
            schedule_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (0, -1), colors.lightgrey),
                ('TEXTCOLOR', (0, 0), (0, -1), colors.black),
                ('ALIGN', (0, 0), (0, -1), 'LEFT'),
                ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
                ('TOPPADDING', (0, 0), (-1, -1), 6),
                ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ]))
            elements.append(schedule_table)
            elements.append(Spacer(1, 0.3*inch))
            
            # Display tasks in the schedule
            elements.append(Paragraph("Farming Tasks", section_style))
            
            if 'tasks' in schedule_data and schedule_data['tasks']:
                # Create table header
                task_data = [["Task", "Category", "Due Date", "Status"]]
                
                # Add task rows - make a separate table for descriptions to avoid overcrowding
                task_rows = []
                task_descriptions = []
                
                for idx, task in enumerate(schedule_data['tasks'], 1):
                    due_date = task.get('due_date', 'Not set')
                    if isinstance(due_date, str):
                        due_date_display = due_date
                    else:
                        due_date_display = due_date.strftime('%b %d, %Y') if due_date else 'Not set'
                    
                    task_rows.append([
                        task.get('title', 'Unnamed task'),
                        task.get('category', 'General'),
                        due_date_display,
                        task.get('status', 'pending').capitalize()
                    ])
                    
                    # Store description for separate table
                    task_descriptions.append([
                        f"{idx}.",
                        task.get('title', 'Unnamed task'),
                        task.get('description', 'No description')
                    ])
                
                # Add all rows to the tasks table
                task_data.extend(task_rows)
                
                # Create the task table with adjusted column widths
                task_table = Table(task_data, colWidths=[2.2*inch, 1.2*inch, 1.2*inch, 0.9*inch])
                task_table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                    ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                    ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                    ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
                    ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
                    ('TOPPADDING', (0, 0), (-1, -1), 6),
                    ('GRID', (0, 0), (-1, -1), 1, colors.black),
                ]))
                elements.append(task_table)
                
                # Add a spacer before the descriptions
                elements.append(Spacer(1, 0.2*inch))
                
                # Add description table header
                elements.append(Paragraph("Task Descriptions", section_style))
                
                # Create description table
                desc_header = [["#", "Task", "Description"]]
                desc_data = desc_header + task_descriptions
                
                desc_table = Table(desc_data, colWidths=[0.3*inch, 1.8*inch, 3.4*inch])
                desc_table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                    ('ALIGN', (0, 0), (0, -1), 'CENTER'),
                    ('ALIGN', (1, 0), (1, -1), 'LEFT'),
                    ('ALIGN', (2, 0), (2, -1), 'LEFT'),
                    ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                    ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
                    ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
                    ('TOPPADDING', (0, 0), (-1, -1), 6),
                    ('GRID', (0, 0), (-1, -1), 1, colors.black),
                ]))
                elements.append(desc_table)
            else:
                elements.append(Paragraph("No tasks have been scheduled yet.", normal_style))
        else:
            elements.append(Paragraph("No schedule information available.", normal_style))
        
        # Get plant notes if available
        from app.db.farm_planner import get_plant_notes_by_farm
        notes = get_plant_notes_by_farm(str(farm_data['_id']))
        
        if notes and len(notes) > 0:
            elements.append(Paragraph("Plant Notes", subtitle_style))
            
            # Note type display mapping
            note_type_display = {
                'observation': 'Observation',
                'disease': 'Disease',
                'pest': 'Pest Problem',
                'growth': 'Growth',
                'maintenance': 'Maintenance',
                'harvest': 'Harvest'
            }
            
            # Split notes into location/metadata table and content table to avoid overcrowding
            notes_metadata = [["#", "Plant Location", "Title", "Type", "Date"]]
            notes_content = [["#", "Title", "Content"]]
            
            # Add note rows
            for idx, note in enumerate(notes, 1):
                created_at = note.get('created_at', 'Not recorded')
                if isinstance(created_at, str):
                    date_display = created_at
                else:
                    date_display = created_at.strftime('%b %d, %Y') if created_at else 'Not recorded'
                
                # Adjust row and column to be 1-indexed for user display
                row_idx = note.get('row', 0) + 1
                col_idx = note.get('col', 0) + 1
                
                # Add to metadata table
                notes_metadata.append([
                    f"{idx}.",
                    f"Row {row_idx}, Col {col_idx}",
                    note.get('title', 'Untitled'),
                    note_type_display.get(note.get('type', ''), note.get('type', 'General')),
                    date_display
                ])
                
                # Add to content table
                notes_content.append([
                    f"{idx}.",
                    note.get('title', 'Untitled'),
                    note.get('content', 'No content')
                ])
            
            # Create the notes metadata table
            notes_meta_table = Table(notes_metadata, colWidths=[0.3*inch, 1.2*inch, 1.5*inch, 1*inch, 1.5*inch])
            notes_meta_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (0, -1), 'CENTER'),
                ('ALIGN', (1, 0), (-1, -1), 'LEFT'),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
                ('TOPPADDING', (0, 0), (-1, -1), 6),
                ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ]))
            elements.append(notes_meta_table)
            elements.append(Spacer(1, 0.2*inch))
            
            # Add content table header
            elements.append(Paragraph("Note Details", section_style))
            
            # Create the notes content table
            notes_content_table = Table(notes_content, colWidths=[0.3*inch, 1.2*inch, 4*inch])
            notes_content_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (0, -1), 'CENTER'),
                ('ALIGN', (1, 0), (1, -1), 'LEFT'),
                ('ALIGN', (2, 0), (2, -1), 'LEFT'),
                ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
                ('TOPPADDING', (0, 0), (-1, -1), 6),
                ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ]))
            elements.append(notes_content_table)
        else:
            elements.append(Paragraph("Plant Notes", subtitle_style))
            elements.append(Paragraph("No plant notes recorded yet.", normal_style))
        
        # Add footer with timestamp
        def add_footer(canvas, doc):
            canvas.saveState()
            canvas.setFont('Helvetica', 8)
            footer_text = f"Generated on {datetime.now().strftime('%B %d, %Y at %H:%M')}"
            canvas.drawRightString(6.5*inch, 0.5*inch, footer_text)
            page_num = canvas.getPageNumber()
            canvas.drawCentredString(4.25*inch, 0.5*inch, f"Page {page_num}")
            canvas.restoreState()
        
        # Build the PDF
        doc.build(elements, onFirstPage=add_footer, onLaterPages=add_footer)
        
        print(f"PDF generated successfully at: {filepath}")
        
        # Return success and the filename for the download URL
        return {
            "success": True,
            "message": "PDF plan generated successfully",
            "filename": filename
        }
    except Exception as e:
        print(f"Error generating PDF: {str(e)}")
        # Return failure
        return {
            "success": False,
            "message": f"Failed to generate PDF: {str(e)}"
        }

