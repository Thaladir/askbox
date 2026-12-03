from pathlib import Path
import os
import sys

# Install the archive in ~/askbox on the US PythonAnywhere service.
project = Path.home() / 'askbox'
sys.path.insert(0, str(project))
os.environ['PUBLIC_BASE_URL'] = f'https://{Path.home().name.lower()}.pythonanywhere.com'
os.environ['BOX_DATA'] = str(Path.home() / 'askbox-data')
os.environ['BOX_FONT'] = str(project / 'fonts' / 'NotoSansCJKsc-Regular.otf')

from app import app as application
