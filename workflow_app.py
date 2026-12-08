
import io
import re
import zipfile

import pandas as pd
import streamlit as st
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.pdfgen import canvas


# Colors used on the certificate
NAVY = colors.HexColor("#1F3A5F")
GOLD = colors.HexColor("#C9A227")
DARK_TEXT = colors.HexColor("#222222")
MUTED_TEXT = colors.HexColor("#555555")

# Sample CSV content for the download button
SAMPLE_CSV = (
    "name,event,date\n"
    "Aarav Sharma,Workflow Automation Hackathon,2026-12-08\n"
    "Priya Nair,Workflow Automation Hackathon,2026-12-08\n"
    "Rohan Verma,Workflow Automation Hackathon,2026-12-08\n"
)


def fit_font_size(pdf_canvas, text, font_name, max_size, min_size, max_width):
    """Shrink font size if text is too wide so it never overlaps the borders."""
    size = max_size
    while size > min_size and pdf_canvas.stringWidth(text, font_name, size) > max_width:
        size -= 1
    return size


def create_certificate_pdf(name, event, date_text, cert_id):
    """Create one landscape A4 PDF certificate and return it as bytes."""
    buffer = io.BytesIO()
    width, height = landscape(A4)  # 841.89 x 595.28 points
    center_x = width / 2

    c = canvas.Canvas(buffer, pagesize=landscape(A4))
    c.setTitle(f"Certificate - {name}")

    # 1. Outer thick navy border
    c.setStrokeColor(NAVY)
    c.setLineWidth(6)
    c.rect(24, 24, width - 48, height - 48)

    # 2. Inner thin gold border
    c.setStrokeColor(GOLD)
    c.setLineWidth(1.5)
    c.rect(36, 36, width - 72, height - 72)

    # 3. Title: CERTIFICATE / OF PARTICIPATION
    c.setFillColor(NAVY)
    c.setFont("Helvetica-Bold", 38)
    c.drawCentredString(center_x, height - 95, "CERTIFICATE")

    c.setFillColor(GOLD)
    c.setFont("Helvetica-Bold", 18)
    c.drawCentredString(center_x, height - 125, "OF PARTICIPATION")

    # 4. Presentation line
    c.setFillColor(DARK_TEXT)
    c.setFont("Helvetica", 14)
    c.drawCentredString(center_x, height - 170, "This is proudly presented to")

    # 5. Participant name (large bold) with a line underneath
    max_text_width = width - 160
    name_size = fit_font_size(c, name, "Helvetica-Bold", 32, 16, max_text_width)
    c.setFillColor(NAVY)
    c.setFont("Helvetica-Bold", name_size)
    name_y = height - 220
    c.drawCentredString(center_x, name_y, name)

    # Underline sized nicely under the name
    name_width = c.stringWidth(name, "Helvetica-Bold", name_size)
    line_half_width = max(180, min((name_width / 2) + 30, (width - 140) / 2))
    c.setStrokeColor(GOLD)
    c.setLineWidth(1.5)
    c.line(center_x - line_half_width, name_y - 12, center_x + line_half_width, name_y - 12)

    # 6. Event participation text
    c.setFillColor(DARK_TEXT)
    c.setFont("Helvetica", 14)
    c.drawCentredString(center_x, height - 270, "for successfully participating in")

    event_size = fit_font_size(c, event, "Helvetica-Bold", 20, 12, max_text_width)
    c.setFillColor(NAVY)
    c.setFont("Helvetica-Bold", event_size)
    c.drawCentredString(center_x, height - 300, event)

    # 7. Two italic appreciation lines
    c.setFillColor(DARK_TEXT)
    c.setFont("Helvetica-Oblique", 13)
    c.drawCentredString(
        center_x,
        height - 340,
        "In recognition of your creativity, dedication and effort,",
    )
    c.drawCentredString(
        center_x,
        height - 360,
        "and for turning a real-world problem into a working solution.",
    )

    # 8. Date line
    c.setFillColor(NAVY)
    c.setFont("Helvetica-Bold", 13)
    c.drawCentredString(center_x, height - 398, f"Date: {date_text}")

    # 9. Two signature lines at left and right
    sig_line_y = height - 465
    sig_label_y = height - 483
    left_center = 220
    right_center = width - 220

    c.setStrokeColor(NAVY)
    c.setLineWidth(1)
    c.line(left_center - 90, sig_line_y, left_center + 90, sig_line_y)
    c.line(right_center - 90, sig_line_y, right_center + 90, sig_line_y)

    c.setFillColor(NAVY)
    c.setFont("Helvetica-Bold", 11)
    c.drawCentredString(left_center, sig_label_y, "Event Organizer")
    c.drawCentredString(right_center, sig_label_y, "Chief Guest / Judge")

    # 10. Certificate ID and gold tagline at the bottom
    c.setFillColor(MUTED_TEXT)
    c.setFont("Helvetica", 10)
    c.drawCentredString(center_x, 78, f"Certificate ID: {cert_id}")

    c.setFillColor(GOLD)
    c.setFont("Helvetica-BoldOblique", 12)
    c.drawCentredString(center_x, 54, "Keep learning. Keep building. Keep automating.")

    c.showPage()
    c.save()
    buffer.seek(0)
    return buffer.getvalue()


def clean_participant_data(df):
    """Validate columns, remove empty rows, and remove duplicate names."""
    # Standardize column names so minor capitalization/spacing differences work
    df = df.copy()
    df.columns = [str(col).strip().lower() for col in df.columns]

    required_cols = ["name", "event", "date"]
    missing = [col for col in required_cols if col not in df.columns]
    if missing:
        raise ValueError(f"Missing required column(s): {', '.join(missing)}")

    # Keep only the 3 required columns and clean text values
    df = df[required_cols].fillna("")
    for col in required_cols:
        df[col] = df[col].astype(str).str.strip()

    # Step 1: Remove rows where any required field (name, event, or date) is empty
    valid_mask = (df["name"] != "") & (df["event"] != "") & (df["date"] != "")
    empty_removed = int((~valid_mask).sum())
    df = df[valid_mask].copy()

    # Step 2: Remove duplicate names (case-insensitive)
    df["_name_key"] = df["name"].str.lower()
    before_dedup = len(df)
    df = df.drop_duplicates(subset=["_name_key"], keep="first").drop(columns=["_name_key"])
    duplicates_removed = before_dedup - len(df)

    df = df.reset_index(drop=True)
    return df, empty_removed, duplicates_removed


def safe_filename(text):
    """Turn a person's name into a clean filename for inside the ZIP."""
    cleaned = re.sub(r"[^A-Za-z0-9_-]+", "_", text.strip())
    return cleaned.strip("_") or "participant"


def build_certificates_zip(clean_df):
    """Generate all PDFs with a progress bar and package them into one ZIP file."""
    total = len(clean_df)
    progress_bar = st.progress(0)
    status_text = st.empty()

    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zip_file:
        for index, row in enumerate(clean_df.itertuples(index=False), start=1):
            cert_id = f"HK2026-{index:03d}"
            pdf_bytes = create_certificate_pdf(row.name, row.event, row.date, cert_id)
            pdf_name = f"{cert_id}_{safe_filename(row.name)}.pdf"
            zip_file.writestr(pdf_name, pdf_bytes)

            # Update progress bar and status message
            progress_bar.progress(index / total)
            status_text.text(f"Generated {index} of {total} certificates ({row.name})")

    zip_buffer.seek(0)
    return zip_buffer.getvalue()


def main():
    st.set_page_config(page_title="Bulk Certificate Generator", page_icon="🎓", layout="centered")
    st.title("Bulk PDF Certificate Automation")
    st.write("Upload a CSV file to automatically validate participants and generate PDF certificates in bulk.")

    # Feature 1: Download sample CSV button
    st.download_button(
        label="Download sample CSV",
        data=SAMPLE_CSV,
        file_name="sample_participants.csv",
        mime="text/csv",
    )

    # Feature 2: Upload CSV file
    uploaded_file = st.file_uploader(
        "Upload a CSV file (columns: name, event, date)",
        type=["csv"],
    )

    if uploaded_file is None:
        return

    # Clear old ZIP output if the user uploads a different file
    file_signature = f"{uploaded_file.name}:{uploaded_file.size}"
    if st.session_state.get("last_file") != file_signature:
        st.session_state["last_file"] = file_signature
        st.session_state.pop("zip_bytes", None)
        st.session_state.pop("cert_count", None)

    try:
        raw_df = pd.read_csv(uploaded_file, dtype=str)
        clean_df, empty_removed, duplicates_removed = clean_participant_data(raw_df)
    except Exception as err:
        st.error(f"Could not process CSV: {err}")
        return

    # Feature 3: Show validation summary
    total_removed = empty_removed + duplicates_removed
    st.info(
        f"Validation complete: removed {total_removed} row(s) "
        f"({empty_removed} empty row(s) and {duplicates_removed} duplicate name(s)). "
        f"{len(clean_df)} valid participant(s) ready."
    )

    if clean_df.empty:
        st.warning("No valid rows left after validation. Please check your CSV file.")
        return

    st.dataframe(clean_df)

    # Feature 4: Run workflow button
    if st.button("Run workflow", type="primary"):
        zip_bytes = build_certificates_zip(clean_df)
        st.session_state["zip_bytes"] = zip_bytes
        st.session_state["cert_count"] = len(clean_df)

    # Feature 5: Show time saved + ZIP download once generated
    if "zip_bytes" in st.session_state:
        cert_count = st.session_state["cert_count"]
        minutes_saved = cert_count * 2
        st.success(
            f"Created {cert_count} certificate(s)! "
            f"Estimated time saved: {minutes_saved} minutes (2 minutes per certificate)."
        )
        st.download_button(
            label="Download all certificates (ZIP)",
            data=st.session_state["zip_bytes"],
            file_name="certificates.zip",
            mime="application/zip",
        )


if __name__ == "__main__":
    main()
