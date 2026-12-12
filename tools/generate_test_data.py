
from pathlib import Path
from PIL import Image, ImageDraw
from reportlab.pdfgen import canvas

ROOT_DIR = Path(__file__).resolve().parent
DATA_DIR = ROOT_DIR / "test_data"

DATA_DIR.mkdir(exist_ok=True)


def generate_image(filename, width, height, label):

    image = Image.new(
        "RGB",
        (width, height),
        "#E8EEF8"
    )

    draw = ImageDraw.Draw(image)

    center = width // 2

    # Dummy head
    draw.ellipse(
        (
            center - 65,
            70,
            center + 65,
            200
        ),
        fill="#64748B"
    )

    # Dummy body
    draw.rounded_rectangle(
        (
            center - 110,
            215,
            center + 110,
            height - 60
        ),
        radius=35,
        fill="#334155"
    )

    draw.text(
        (15, 15),
        "SYNTHETIC QA DATA",
        fill="black"
    )

    draw.text(
        (15, height - 30),
        label,
        fill="black"
    )

    path = DATA_DIR / filename

    image.save(
        path,
        format="JPEG",
        quality=85,
        optimize=True
    )

    print(f"Created: {filename}")


def generate_pdf(filename, title, lines):

    path = DATA_DIR / filename

    pdf = canvas.Canvas(str(path))

    pdf.setTitle(title)

    pdf.setFont("Helvetica-Bold", 20)
    pdf.drawString(50, 780, title)

    pdf.setFont("Helvetica", 12)

    y = 730

    for line in lines:
        pdf.drawString(50, y, line)
        y -= 25

    pdf.setFont("Helvetica-Bold", 12)

    pdf.drawString(
        50,
        100,
        "SYNTHETIC DATA - QA TESTING ONLY"
    )

    pdf.drawString(
        50,
        75,
        "NOT A REAL OR OFFICIAL DOCUMENT"
    )

    pdf.save()

    print(f"Created: {filename}")


generate_image(
    "profile.jpg",
    400,
    400,
    "QA PROFILE IMAGE"
)

generate_image(
    "half_body.jpg",
    600,
    800,
    "QA HALF BODY IMAGE"
)

generate_pdf(
    "resume.pdf",
    "QA TEST RESUME",
    [
        "Name: Test Automation",
        "Nickname: QA",
        "Education: Test University",
        "Position: QA Tester",
        "Skills: Python, Playwright, Pytest",
        "Experience: Automation Testing",
        "Email: qa.staff01@example.com"
    ]
)

generate_pdf(
    "language_certificate.pdf",
    "QA LANGUAGE TEST SAMPLE",
    [
        "Name: Test Automation",
        "Language: English",
        "Test type: TOEIC sample",
        "Sample score: 750",
        "This is not an official certificate."
    ]
)

limits = {
    "profile.jpg": 200 * 1024,
    "half_body.jpg": 500 * 1024,
    "resume.pdf": 500 * 1024,
    "language_certificate.pdf": 500 * 1024
}

print("\nFILE SIZE VALIDATION")
print("-" * 50)

for filename, limit in limits.items():

    path = DATA_DIR / filename
    size = path.stat().st_size

    assert size <= limit, (
        f"{filename} exceeds size limit"
    )

    print(
        f"PASS: {filename} "
        f"({size / 1024:.2f} KB)"
    )

print("-" * 50)
print("QA TEST DATA GENERATION COMPLETED")
print("No data was submitted to the website.")
