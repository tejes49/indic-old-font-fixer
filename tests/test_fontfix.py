"""Run with: python -m pytest tests
Downloads the model from Hugging Face, or uses a local folder if MODEL_DIR is set."""
import os, sys
import pytest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from fontfix import FontFixer


@pytest.fixture(scope='module')
def fixer():
    folder = os.environ.get('MODEL_DIR')
    if not folder:
        from huggingface_hub import snapshot_download
        folder = snapshot_download('tejes49/indic-old-font-fixer')
    return FontFixer(folder)


@pytest.mark.parametrize('text, right', [
    ('jkpo;ehL muR mwptpg;G Notice No. 14', 'தமிழ்நாடு அரசு அறிவிப்பு Notice No. 14'),
    ('khtl;l Ml;rpaUf;fhf> fpU\\;zfpup.', 'மாவட்ட ஆட்சியருக்காக, கிருஷ்ணகிரி.'),
    ('îI›ï£´ Üó² ÜPMŠ¹ Dt. 12.05.2024', 'தமிழ்நாடு அரசு அறிவிப்பு Dt. 12.05.2024'),
    ('Hkkjr ljdkj dk;kZy; ds fy, vkosnu i= Form No. 7', 'भारत सरकार कार्यालय के लिए आवेदन पत्र Form No. 7'),
    ('dk;kZy; ,oa ’kiFk i=', 'कार्यालय एवं शपथ पत्र'),
    ('Hkkjr dk Js’B fo|ky;', 'भारत का श्रेष्ठ विद्यालय'),
    ('“Hkkjr ljdkj” dk;kZy; ds fy,', '“भारत सरकार” कार्यालय के लिए'),
])
def test_old_fonts(fixer, text, right):
    assert fixer.fix(text) == right


@pytest.mark.parametrize('text', [
    'Please don’t send the “old” file to office@tn.gov.in',
    'தமிழ்நாடு அரசு அறிவிப்பு',
    'भारत सरकार',
    '12.05.2024 | 1,500/-',
    '  two  spaces\tand a tab ',
    '',
])
def test_left_alone(fixer, text):
    assert fixer.fix(text) == text
