from pathlib import Path
from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[1]
OUTPUT_DIR = ROOT / "tests" / "fixtures"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

image = Image.new("RGB", (1400, 1000), "#F8F5EA")
draw = ImageDraw.Draw(image)


def get_font(size, bold=False):
    filename = "arialbd.ttf" if bold else "arial.ttf"

    try:
        return ImageFont.truetype(filename, size)
    except OSError:
        return ImageFont.load_default(size=size)


# Front and back packaging panels
draw.rectangle((30, 30, 680, 970), fill="#214E38")
draw.rectangle((720, 30, 1370, 970), fill="#FFFFFF")


# Front panel
draw.text(
    (355, 110),
    "PILGRIM",
    font=get_font(55, True),
    fill="#FFFFFF",
    anchor="mm"
)

front_lines = [
    ("Rosemary Hair", 240, 48),
    ("Growth Oil", 300, 48),
    ("with Biotin & Castor Oil", 390, 30),
    ("Nourishes the scalp", 510, 30),
    ("Cures hair fall", 570, 35),
    ("Non-greasy formula", 630, 30),
    ("150 ml", 850, 48)
]

for text, y, size in front_lines:
    draw.text(
        (355, y),
        text,
        font=get_font(size, True),
        fill="#FFFFFF",
        anchor="mm"
    )


# Back panel
x = 750
y = 65


def add_line(text, size=23, bold=False):
    global y

    draw.text(
        (x, y),
        text,
        font=get_font(size, bold),
        fill="#17251D"
    )

    y += size + 12


add_line("Rosemary Hair Growth Oil", 30, True)
add_line("with Biotin & Castor Oil")

y += 15

add_line("INGREDIENTS", 26, True)
add_line("Ricinus Communis (Castor) Seed Oil")
add_line("Rosmarinus Officinalis (Rosemary)")
add_line("Leaf Oil, Cocos Nucifera Oil, Biotin")

y += 15

add_line("DIRECTIONS FOR USE", 26, True)
add_line("Apply to scalp and massage gently.")

add_line("CAUTIONS", 26, True)
add_line("For external use only.")
add_line("Avoid contact with eyes.")

y += 15

add_line("MRP Rs 799.00", 32, True)
add_line("Inclusive of all taxes")
add_line("Net Quantity: 150 ml", 30, True)
add_line("Batch No.: TEST001")
add_line("Mfg. Date: 12/2026")
add_line("Use before: 11/2028")

y += 10

add_line("Manufactured by: Demo Cosmetics Pvt. Ltd.", 21)
add_line("Plot 10, Industrial Area, Mumbai, India", 21)
add_line("PIN: 400001", 21)
add_line("Mfg. Licence No.: TEST-LIC-001", 21)
add_line("Customer Care: care@example.com", 21)


# Save separately from original assessment data
output_path = OUTPUT_DIR / "UNSEEN_P2_Test_Artwork.png"

image.save(output_path)

print("Synthetic artwork generated successfully.")
print("Saved to:", output_path)

print("\nExpected compliance findings:")
print("1. MRP_MISMATCH")
print("2. NET_QUANTITY_MISMATCH")
print("3. INGREDIENTS_MISSING")
print("4. PROHIBITED_MEDICAL_CLAIM")