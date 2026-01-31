"""Script to generate sample data files for testing the RAG system."""
import os
import sys

# Ensure the data/sample directory exists
SAMPLE_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "sample")
os.makedirs(SAMPLE_DIR, exist_ok=True)


def create_xlsx():
    """Create a sample Excel spreadsheet."""
    from openpyxl import Workbook

    wb = Workbook()

    # Sheet 1: Sales Data
    ws1 = wb.active
    ws1.title = "Sales Data"
    ws1.append(["Product", "Region", "Q1 Revenue", "Q2 Revenue", "Q3 Revenue", "Total"])
    data = [
        ["AcmeCloud Pro", "North America", 5200000, 5800000, 6400000, 17400000],
        ["AcmeCloud Pro", "Europe", 2100000, 2400000, 2800000, 7300000],
        ["AcmeCloud Pro", "Asia Pacific", 1800000, 2000000, 2300000, 6100000],
        ["AcmeCloud Basic", "North America", 3100000, 3400000, 3600000, 10100000],
        ["AcmeCloud Basic", "Europe", 1200000, 1400000, 1500000, 4100000],
        ["AcmeLicense", "North America", 4500000, 4200000, 4100000, 12800000],
        ["AcmeLicense", "Europe", 2200000, 2100000, 2000000, 6300000],
        ["Professional Services", "Global", 1500000, 1600000, 1700000, 4800000],
    ]
    for row in data:
        ws1.append(row)

    # Sheet 2: Employee Metrics
    ws2 = wb.create_sheet("Employee Metrics")
    ws2.append(["Department", "Headcount", "New Hires Q3", "Attrition Rate %", "Avg Satisfaction"])
    emp_data = [
        ["Engineering", 520, 150, 3.2, 8.1],
        ["Sales", 280, 90, 5.1, 7.5],
        ["Marketing", 120, 40, 4.0, 7.8],
        ["Customer Support", 180, 35, 6.2, 7.2],
        ["Product Management", 85, 15, 2.5, 8.5],
        ["Operations", 65, 10, 3.0, 7.9],
    ]
    for row in emp_data:
        ws2.append(row)

    path = os.path.join(SAMPLE_DIR, "acme_financials.xlsx")
    wb.save(path)
    print(f"Created: {path}")


def create_docx():
    """Create a sample DOCX document."""
    from docx import Document

    doc = Document()
    doc.add_heading("Acme Corporation - Technical Architecture Document", level=0)

    doc.add_heading("1. Introduction", level=1)
    doc.add_paragraph(
        "This document describes the technical architecture of the AcmeCloud platform. "
        "The platform serves over 2,340 enterprise clients and processes an average of "
        "50 million API requests per day."
    )

    doc.add_heading("2. System Architecture", level=1)
    doc.add_paragraph(
        "AcmeCloud follows a microservices architecture deployed on Kubernetes. "
        "The system consists of 42 individual services communicating via gRPC and "
        "message queues. The primary data store is PostgreSQL with read replicas, "
        "supplemented by Redis for caching and Elasticsearch for full-text search."
    )

    doc.add_heading("2.1 Core Services", level=2)
    doc.add_paragraph(
        "The core services include the Authentication Service (OAuth 2.0 + SAML), "
        "the Data Ingestion Pipeline (Apache Kafka), the Analytics Engine (Apache Spark), "
        "and the API Gateway (Kong). Each service is independently deployable and "
        "horizontally scalable."
    )

    doc.add_heading("2.2 Data Layer", level=2)
    doc.add_paragraph(
        "Data is stored across multiple tiers: hot storage in PostgreSQL and Redis, "
        "warm storage in Apache Parquet files on S3, and cold storage in Glacier. "
        "The total data footprint is approximately 850 TB across all tiers."
    )

    doc.add_heading("3. Security Architecture", level=1)
    doc.add_paragraph(
        "AcmeCloud implements a zero-trust security model. All service-to-service "
        "communication is encrypted using mTLS. The platform is SOC 2 Type II "
        "certified and compliant with GDPR, HIPAA, and PCI-DSS requirements. "
        "Regular penetration testing is conducted quarterly by an independent "
        "security firm."
    )

    doc.add_heading("4. Deployment and Infrastructure", level=1)
    doc.add_paragraph(
        "The platform is deployed across 12 global data centers using a multi-region "
        "active-active configuration. Average API response time is under 50ms for "
        "the 99th percentile. The system maintains 99.99% uptime SLA."
    )

    path = os.path.join(SAMPLE_DIR, "acme_architecture.docx")
    doc.save(path)
    print(f"Created: {path}")


def create_pptx():
    """Create a sample PPTX presentation."""
    from pptx import Presentation
    from pptx.util import Inches

    prs = Presentation()

    # Slide 1: Title
    slide = prs.slides.add_slide(prs.slide_layouts[0])
    slide.shapes.title.text = "Acme Corporation - Q3 2024 Investor Presentation"
    slide.placeholders[1].text = "October 2024 | Confidential"

    # Slide 2: Revenue Overview
    slide = prs.slides.add_slide(prs.slide_layouts[1])
    slide.shapes.title.text = "Revenue Overview"
    body = slide.placeholders[1]
    body.text = (
        "Total Revenue: $45.2M (+12% YoY)\n"
        "Cloud Services: $28.1M (+23% YoY)\n"
        "Software Licensing: $12.4M (-3% YoY)\n"
        "Professional Services: $4.7M (+8% YoY)"
    )

    # Slide 3: Growth Metrics
    slide = prs.slides.add_slide(prs.slide_layouts[1])
    slide.shapes.title.text = "Key Growth Metrics"
    body = slide.placeholders[1]
    body.text = (
        "Enterprise Clients: 2,340 (+24% YoY)\n"
        "Annual Recurring Revenue: $165M (+28% YoY)\n"
        "Net Promoter Score: 72 (+7 QoQ)\n"
        "Customer Churn Rate: 2.1% (industry avg: 5.8%)"
    )

    # Slide 4: Product Roadmap
    slide = prs.slides.add_slide(prs.slide_layouts[1])
    slide.shapes.title.text = "Product Roadmap - Q4 2024"
    body = slide.placeholders[1]
    body.text = (
        "1. AI-powered predictive analytics module\n"
        "2. European data center expansion (Frankfurt, London)\n"
        "3. Self-service onboarding portal\n"
        "4. Advanced API rate limiting and throttling\n"
        "5. ISO 27001 certification completion"
    )

    # Slide 5: Financial Outlook
    slide = prs.slides.add_slide(prs.slide_layouts[1])
    slide.shapes.title.text = "Q4 2024 Financial Outlook"
    body = slide.placeholders[1]
    body.text = (
        "Revenue Guidance: $47-49M (+15-18% YoY)\n"
        "Full Year 2024 Projection: $175-180M\n"
        "R&D Investment: $15M in Q4\n"
        "Planned Headcount: +200 by year-end"
    )

    path = os.path.join(SAMPLE_DIR, "acme_investor_deck.pptx")
    prs.save(path)
    print(f"Created: {path}")


if __name__ == "__main__":
    print("Creating sample data files...")
    create_xlsx()
    create_docx()
    create_pptx()
    print("Done! Sample files created in data/sample/")
