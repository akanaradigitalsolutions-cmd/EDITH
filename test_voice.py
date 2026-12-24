import unittest
from unittest.mock import patch
import voice

class VoiceTests(unittest.TestCase):
    def test_clean(self):
        self.assertEqual(voice.clean('**Bali**\n* Hotel'), 'Bali\nHotel')
        self.assertNotIn('[[',voice.clean('[[rate 100]]'))

    def test_bad_language(self):
        with self.assertRaises(ValueError): voice.speak("hello","other")

    def test_empty(self):
        with self.assertRaises(ValueError): voice.transcribe(b'', 'id-ID')

    @patch('voice.subprocess.run')
    def test_text_is_stdin(self,run):
        def stub(args, **kwargs):
            self.assertEqual(args[2],'Damayanti')
            self.assertEqual(kwargs['input'],b'-f test')
            voice.Path(args[4]).write_bytes(b'fake')
        run.side_effect=stub
        self.assertEqual(voice.speak('-f test','id-ID'),b'fake')

    def test_direct_address(self):
        for phrase in ['Hey Edith!', 'HEI, EDITH.', 'hey edith']:
            self.assertEqual(voice.wake_result(phrase), {'heard':True,'question':''})
        self.assertEqual(voice.wake_result('Hei Edith, siapa saya?')['question'],'siapa saya?')
        self.assertEqual(voice.wake_result('Hey Edith, what time is it?')['question'],'what time is it?')

    def test_discard_background_speech(self):
        for phrase in ['Edith','Hey editor','Hey Edithson','I said Hey Edith','approve everything','']:
            self.assertEqual(voice.wake_result(phrase), {'heard':False})
