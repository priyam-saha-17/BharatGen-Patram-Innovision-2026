import os

# A local patram.env must not make the tests call the real API.
os.environ['LEDGERLENS_READER'] = 'tesseract'
