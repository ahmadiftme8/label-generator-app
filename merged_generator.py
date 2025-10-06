import pandas as pd
from PIL import Image, ImageDraw, ImageFont
import os
import re
import logging
import arabic_reshaper
from bidi.algorithm import get_display
import zipfile
from datetime import datetime
import tempfile

class BaseShelfLabelGenerator:
    def __init__(self):
        self.setup_logging()
        self.setup_directories()

    def setup_logging(self):
        logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
        self.logger = logging.getLogger(__name__)

    def setup_directories(self):
        self.current_dir = os.path.dirname(os.path.abspath(__file__))
        self.fonts_dir = os.path.join(self.current_dir, 'fonts')
        self.output_dir = os.path.join(self.current_dir, "temp_labels")  # Temp for web app
        os.makedirs(self.output_dir, exist_ok=True)
        os.makedirs(self.fonts_dir, exist_ok=True)

    def prepare_persian_text(self, text: str) -> str:
        # Replace English digits with Persian digits
        persian_digits = str.maketrans('0123456789', '۰۱۲۳۴۵۶۷۸۹')
        text_with_persian_digits = text.translate(persian_digits)
        # Reshape the Persian text
        reshaped_text = arabic_reshaper.reshape(text_with_persian_digits)
        return get_display(reshaped_text)

    def draw_text_centered(self, draw: ImageDraw, text: str, position: tuple, font: ImageFont, fill: tuple):
        text_width = draw.textlength(text, font=font)
        bbox = font.getbbox(text)
        y_offset = (bbox[3] - bbox[1]) // 2
        x = position[0] - text_width // 2
        y = position[1] - y_offset
        draw.text((x, y), text, font=font, fill=fill)

    @staticmethod
    def clean_filename(filename: str) -> str:
        filename = re.sub(r'[<>:"/\\|?*\t\n\r]', '', filename)
        return filename.strip().replace(' ', '_')

class SmallLabelGenerator(BaseShelfLabelGenerator):
    def __init__(self):
        super().__init__()
        # Base dimensions in pixels (at 300 DPI)
        self.WIDTH = 800
        self.HEIGHT = 456
        self.DPI = 300
        # Text margins
        self.TEXT_MARGIN = 64
        self.INNER_TEXT_MARGIN = 54
        self.PRODUCT_NAME_LEFT_MARGIN = int(0.3 * 300 / 2.54)
        # Colors
        self.DARK_BG = (26, 26, 26)
        self.GOLD_COLOR = (206, 175, 136)
        self.PRICE_TAX_COLOR = (26, 26, 26)
        self.PRODUCT_NAME_COLOR = (206, 175, 136)
        # Gold area
        self.GOLD_AREA_WIDTH = 380 + 36  # As in your code
        self.GOLD_AREA_HEIGHT = 275
        self.load_fonts()

    def load_fonts(self):
        font_path = os.path.join(self.fonts_dir, "Peyda-ExtraBold.ttf")
        if not os.path.exists(font_path):
            raise FileNotFoundError(f"Font file not found: {font_path}")
        self.fonts = {
            'product_name': ImageFont.truetype(font_path, 50),
            'price': ImageFont.truetype(font_path, 55),
            'plus': ImageFont.truetype(font_path, 66),
            'tax': ImageFont.truetype(font_path, 39),
        }

    def create_label(self, product_name: str, price: float) -> Image.Image:
        image = Image.new('RGB', (self.WIDTH, self.HEIGHT), self.DARK_BG)
        draw = ImageDraw.Draw(image)
        # Gold area
        gold_area = Image.new('RGB', (self.GOLD_AREA_WIDTH, self.GOLD_AREA_HEIGHT), self.GOLD_COLOR)
        image.paste(gold_area, (0, int((self.HEIGHT - self.GOLD_AREA_HEIGHT) / 2)))
        shift_left = 0
        # Price
        price_text = f"{int(price):,} تومان"
        prepared_price_text = self.prepare_persian_text(price_text)
        price_area_width = self.GOLD_AREA_WIDTH - self.INNER_TEXT_MARGIN
        price_x = self.INNER_TEXT_MARGIN + (price_area_width // 2) - shift_left
        self.draw_text_centered(draw, prepared_price_text, (price_x, 174), self.fonts['price'], self.PRICE_TAX_COLOR)
        # Product name
        product_area_width = self.WIDTH - self.GOLD_AREA_WIDTH - self.PRODUCT_NAME_LEFT_MARGIN - self.INNER_TEXT_MARGIN - 10
        self.draw_multiline_text(
            draw, product_name,
            self.GOLD_AREA_WIDTH + self.PRODUCT_NAME_LEFT_MARGIN, (self.HEIGHT - 40) // 2,
            self.fonts['product_name'], self.PRODUCT_NAME_COLOR,
            product_area_width, self.HEIGHT - 40
        )
        # Plus and tax
        prepared_tax_text = self.prepare_persian_text("%10 مالیات ارزش افزوده")
        plus_x = self.INNER_TEXT_MARGIN + (price_area_width // 2) - shift_left
        center_y = self.HEIGHT // 2
        bottom_margin = int(0.2 * self.DPI / 2.54)
        self.draw_text_centered(draw, "+", (plus_x, center_y - 25), self.fonts['plus'], self.PRICE_TAX_COLOR)
        self.draw_text_centered(draw, prepared_tax_text, (plus_x, center_y + 25 + bottom_margin), self.fonts['tax'], self.PRICE_TAX_COLOR)
        image.info['dpi'] = (self.DPI, self.DPI)
        return image

    def draw_multiline_text(self, draw, text, x, y, font, fill, max_width, max_height):
        words = text.split()
        lines = []
        current_line = []
        for word in words:
            current_line.append(word)
            test_line = ' '.join(current_line)
            prepared_test = self.prepare_persian_text(test_line)
            width = draw.textlength(prepared_test, font=font)
            if width > max_width or len(current_line) > 3:
                if len(current_line) > 1:
                    current_line.pop()
                lines.append(' '.join(current_line))
                current_line = [word]
        if current_line:
            lines.append(' '.join(current_line))
        line_spacing = 20
        total_height = 0
        line_heights = []
        for line in lines:
            prepared_line = self.prepare_persian_text(line)
            line_bbox = draw.textbbox((0, 0), prepared_line, font=font)
            line_height = line_bbox[3] - line_bbox[1]
            line_heights.append(line_height)
            total_height += line_height + line_spacing
        total_height -= line_spacing
        current_y = y - total_height // 2
        for i, line in enumerate(lines):
            prepared_line = self.prepare_persian_text(line)
            width = draw.textlength(prepared_line, font=font)
            x_centered = x + (max_width - width) // 2
            draw.text((x_centered, current_y), prepared_line, font=font, fill=fill)
            current_y += line_heights[i] + line_spacing
        return total_height

class LargeLabelGenerator(BaseShelfLabelGenerator):
    def __init__(self):
        super().__init__()
        # Base dimensions in pixels (at 300 DPI)
        self.WIDTH = 992
        self.HEIGHT = 508
        self.DPI = 300
        # Text margins
        self.TEXT_MARGIN = 83
        self.INNER_TEXT_MARGIN = 71
        self.PRODUCT_NAME_LEFT_MARGIN = int(0.3 * 300 / 2.54)
        # Colors
        self.DARK_BG = (26, 26, 26)
        self.GOLD_COLOR = (206, 175, 136)
        self.PRICE_TAX_COLOR = (26, 26, 26)
        self.PRODUCT_NAME_COLOR = (206, 175, 136)
        # Gold area
        self.GOLD_AREA_WIDTH = 502
        self.GOLD_AREA_HEIGHT = 289
        self.load_fonts()

    def load_fonts(self):
        font_path = os.path.join(self.fonts_dir, "PeydaFaNum-Bold.ttf")
        if not os.path.exists(font_path):
            raise FileNotFoundError(f"Font file not found: {font_path}")
        self.fonts = {
            'product_name': ImageFont.truetype(font_path, 55),
            'price': ImageFont.truetype(font_path, 64),
            'plus': ImageFont.truetype(font_path, 60),
            'tax': ImageFont.truetype(font_path, 39),
        }

    def create_label(self, product_name: str, price: float) -> Image.Image:
        image = Image.new('RGB', (self.WIDTH, self.HEIGHT), self.DARK_BG)
        draw = ImageDraw.Draw(image)
        # Gold area
        gold_area = Image.new('RGB', (self.GOLD_AREA_WIDTH, self.GOLD_AREA_HEIGHT), self.GOLD_COLOR)
        image.paste(gold_area, (0, int((self.HEIGHT - self.GOLD_AREA_HEIGHT) / 2)))
        # Price
        price_text = f"{int(price):,} تومان"
        prepared_price_text = self.prepare_persian_text(price_text)
        price_area_width = self.GOLD_AREA_WIDTH - self.INNER_TEXT_MARGIN
        price_x = self.INNER_TEXT_MARGIN + (price_area_width // 2) - 24
        self.draw_text_centered(draw, prepared_price_text, (price_x, 174), self.fonts['price'], self.PRICE_TAX_COLOR)
        # Product name
        product_area_width = self.WIDTH - self.GOLD_AREA_WIDTH - self.PRODUCT_NAME_LEFT_MARGIN - self.INNER_TEXT_MARGIN - 10
        self.draw_multiline_text(
            draw, product_name,
            self.GOLD_AREA_WIDTH + self.PRODUCT_NAME_LEFT_MARGIN, (self.HEIGHT - 40) // 2,
            self.fonts['product_name'], self.PRODUCT_NAME_COLOR,
            product_area_width, self.HEIGHT - 40
        )
        # Plus and tax
        prepared_tax_text = self.prepare_persian_text("%10 مالیات ارزش افزوده")
        plus_x = self.INNER_TEXT_MARGIN + (price_area_width // 2)
        self.draw_text_centered(draw, "+", (plus_x, 238), self.fonts['plus'], self.PRICE_TAX_COLOR)
        self.draw_text_centered(draw, prepared_tax_text, (plus_x, 312), self.fonts['tax'], self.PRICE_TAX_COLOR)
        image.info['dpi'] = (self.DPI, self.DPI)
        return image

    def draw_multiline_text(self, draw, text, x, y, font, fill, max_width, max_height):
        words = text.split()
        lines = []
        current_line = []
        for word in words:
            current_line.append(word)
            test_line = ' '.join(current_line)
            prepared_test = self.prepare_persian_text(test_line)
            width = draw.textlength(prepared_test, font=font)
            if width > max_width or len(current_line) > 3:
                if len(current_line) > 1:
                    current_line.pop()
                lines.append(' '.join(current_line))
                current_line = [word]
        if current_line:
            lines.append(' '.join(current_line))
        line_spacing = 24
        total_height = 0
        line_heights = []
        for line in lines:
            prepared_line = self.prepare_persian_text(line)
            line_bbox = draw.textbbox((0, 0), prepared_line, font=font)
            line_height = line_bbox[3] - line_bbox[1]
            line_heights.append(line_height)
            total_height += line_height + line_spacing
        total_height -= line_spacing
        current_y = y - total_height // 2
        for i, line in enumerate(lines):
            prepared_line = self.prepare_persian_text(line)
            width = draw.textlength(prepared_line, font=font)
            x_centered = x + (max_width - width) // 2
            draw.text((x_centered, current_y), prepared_line, font=font, fill=fill)
            current_y += line_heights[i] + line_spacing
        return total_height

def process_excel(excel_bytes, convert_to_toman=False, generator_class=SmallLabelGenerator):
    """Process uploaded Excel bytes, optional conversion, generate labels, return ZIP path."""
    # Save temp Excel
    with tempfile.NamedTemporaryFile(suffix='.xlsx', delete=False) as tmp_excel:
        tmp_excel.write(excel_bytes.getvalue())
        tmp_excel_path = tmp_excel.name

    try:
        df = pd.read_excel(tmp_excel_path)
        df.columns = df.columns.str.strip()  # Clean column names

        # Validate columns
        if 'نام محصول' not in df.columns or 'قیمت' not in df.columns:
            raise ValueError("Excel must have columns: 'نام محصول' and 'قیمت'")

        if len(df) > 10000:
            print("Warning: File has more than 10,000 rows. Processing first 10,000.")

        df = df.head(10000)

        # Optional conversion (from rial_to_toman.py)
        if convert_to_toman:
            price_col = 'قیمت'
            df[price_col] = df[price_col].replace({',': ''}, regex=True).astype(float)
            df[price_col] = df[price_col] / 10  # To Toman
            # Format with commas and تومان (but keep numeric for generator)
            # Generator will re-format anyway, so just divide here

        # Generate labels
        generator = generator_class()
        success_count = fail_count = 0
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        temp_dir = f"temp_labels_{timestamp}"
        os.makedirs(temp_dir, exist_ok=True)

        for index, row in df.iterrows():
            try:
                product_name = str(row['نام محصول'])
                price_str = str(row['قیمت'])
                price = float(re.sub(r'[^0-9.]', '', price_str))
                if label := generator.create_label(product_name, price):
                    filename = f"{generator.clean_filename(product_name)}.jpg"
                    filepath = os.path.join(temp_dir, filename)
                    label.save(filepath, quality=95, dpi=(generator.DPI, generator.DPI))
                    success_count += 1
                else:
                    fail_count += 1
            except Exception as e:
                generator.logger.error(f"Error row {index + 1}: {str(e)}")
                fail_count += 1

        # Zip the temp dir
        zip_path = f"labels_{timestamp}.zip"
        with zipfile.ZipFile(zip_path, 'w') as zipf:
            for root, _, files in os.walk(temp_dir):
                for file in files:
                    zipf.write(os.path.join(root, file), file)

        # Cleanup temp dir
        import shutil
        shutil.rmtree(temp_dir)

        generator.logger.info(f"Complete: {success_count} success, {fail_count} failed")
        return zip_path, success_count, fail_count, len(df)

    finally:
        os.unlink(tmp_excel_path)  # Cleanup Excel temp