# -*- coding: utf-8 -*-
# Standalone utility module — NOT an Odoo model, not imported via __init__.py


CURRENCY_NAMES = {
    'USD': ('Dollar', 'Dollars', 'Cent', 'Cents'),
    'EUR': ('Euro', 'Euros', 'Cent', 'Cents'),
    'GBP': ('Pound', 'Pounds', 'Penny', 'Pence'),
    'INR': ('Rupee', 'Rupees', 'Paisa', 'Paise'),
    'AED': ('Dirham', 'Dirhams', 'Fils', 'Fils'),
    'SAR': ('Riyal', 'Riyals', 'Halala', 'Halalas'),
    'QAR': ('Riyal', 'Riyals', 'Dirham', 'Dirhams'),
    'KWD': ('Dinar', 'Dinars', 'Fils', 'Fils'),
    'BHD': ('Dinar', 'Dinars', 'Fils', 'Fils'),
    'OMR': ('Rial', 'Rials', 'Baisa', 'Baisas'),
    'EGP': ('Pound', 'Pounds', 'Piastre', 'Piastres'),
    'CAD': ('Dollar', 'Dollars', 'Cent', 'Cents'),
    'AUD': ('Dollar', 'Dollars', 'Cent', 'Cents'),
    'JPY': ('Yen', 'Yen', 'Sen', 'Sen'),
    'CNY': ('Yuan', 'Yuan', 'Fen', 'Fen'),
    'CHF': ('Franc', 'Francs', 'Centime', 'Centimes'),
    'PKR': ('Rupee', 'Rupees', 'Paisa', 'Paise'),
    'BDT': ('Taka', 'Taka', 'Paisa', 'Paise'),
    'LKR': ('Rupee', 'Rupees', 'Cent', 'Cents'),
}

SUPPORTED_NUM2WORDS_LANGUAGES = {
    'en', 'ar', 'de', 'es', 'fr', 'hi', 'pt', 'ru', 'tr', 'zh',
    'uk', 'pl', 'ro', 'it', 'nl', 'cs', 'sk', 'sl', 'lt', 'lv',
    'id', 'hu', 'fi', 'sr', 'hr', 'bg', 'ko', 'ja', 'vi', 'fa',
}


def _fallback_convert_int(n):
    """Pure-Python English integer-to-words (no external deps)."""
    if n == 0:
        return 'Zero'
    ones = [
        '', 'One', 'Two', 'Three', 'Four', 'Five', 'Six', 'Seven',
        'Eight', 'Nine', 'Ten', 'Eleven', 'Twelve', 'Thirteen',
        'Fourteen', 'Fifteen', 'Sixteen', 'Seventeen', 'Eighteen', 'Nineteen',
    ]
    tens_words = [
        '', '', 'Twenty', 'Thirty', 'Forty', 'Fifty',
        'Sixty', 'Seventy', 'Eighty', 'Ninety',
    ]
    scales = ['', 'Thousand', 'Million', 'Billion', 'Trillion']

    def chunk(c):
        if c == 0:
            return ''
        if c < 20:
            return ones[c]
        if c < 100:
            return tens_words[c // 10] + ('' if c % 10 == 0 else ' ' + ones[c % 10])
        return (ones[c // 100] + ' Hundred'
                + ('' if c % 100 == 0 else ' and ' + chunk(c % 100)))

    parts = []
    idx = 0
    while n > 0:
        c = n % 1000
        if c:
            w = chunk(c)
            if idx:
                w += ' ' + scales[idx]
            parts.append(w)
        n //= 1000
        idx += 1
    return ' '.join(reversed(parts))


def amount_to_words(amount, currency_code='USD', lang='en', include_currency=True):
    """
    Convert a monetary amount to words.

    Args:
        amount (float): The numeric amount.
        currency_code (str): ISO 4217 currency code.
        lang (str): BCP-47 / num2words language code.
        include_currency (bool): Include the currency name in the output.

    Returns:
        str: Amount expressed in words.
    """
    if amount is None or amount < 0:
        return ''

    whole = int(amount)
    decimal_part = round((amount - whole) * 100)

    # Resolve num2words language — only pass recognised codes
    num2words_lang = lang if lang in SUPPORTED_NUM2WORDS_LANGUAGES else 'en'

    try:
        from num2words import num2words as _n2w
        whole_words = _n2w(whole, lang=num2words_lang).replace(',', '').replace('-', ' ')
        if decimal_part > 0:
            dec_words = _n2w(decimal_part, lang=num2words_lang).replace(',', '').replace('-', ' ')
        else:
            dec_words = ''
    except Exception:
        whole_words = _fallback_convert_int(whole).lower() if whole else 'zero'
        dec_words = _fallback_convert_int(decimal_part).lower() if decimal_part > 0 else ''

    # Capitalise first letter of each word for cheque readability
    whole_words = whole_words.title()
    dec_words = dec_words.title() if dec_words else ''

    if include_currency and currency_code in CURRENCY_NAMES:
        cnames = CURRENCY_NAMES[currency_code]
        main_unit = cnames[0] if whole == 1 else cnames[1]
        sub_unit = cnames[2] if decimal_part == 1 else cnames[3]
        if decimal_part > 0:
            return f"{whole_words} {main_unit} and {dec_words} {sub_unit} Only"
        return f"{whole_words} {main_unit} Only"

    if decimal_part > 0:
        return f"{whole_words} and {dec_words} Only"
    return f"{whole_words} Only"
