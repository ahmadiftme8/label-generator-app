from io import BytesIO
import pandas as pd
from merged_generator import process_excel, SmallLabelGenerator, LargeLabelGenerator

# Create sample DF
df = pd.DataFrame({'نام محصول': ['تست محصول 1', 'تست محصول 2'], 'قیمت': [1200000, 2500000]})

# Simulate Excel bytes correctly (as BytesIO)
output = BytesIO()
with pd.ExcelWriter(output, engine='openpyxl') as writer:
    df.to_excel(writer, index=False)
output.seek(0)  # Reset pointer to start, like a real uploaded file

# Test small with conversion
zip_path, success, fail, total = process_excel(output, convert_to_toman=True, generator_class=SmallLabelGenerator)
print(f"ZIP: {zip_path}, Success: {success}, Fail: {fail}, Total: {total}")