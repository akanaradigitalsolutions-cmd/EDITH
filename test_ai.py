import unittest
from unittest.mock import patch
import local_ai as ai

class TestLocal(unittest.TestCase):
    def test_scope(self):
        with patch('brain.notes',return_value=[
            dict(group='Memory',name='Profile',text='Saya Rita.'),
            dict(group='Conversations',name='Secret',text='Rita'),
            dict(group='Skills',name='Photo',text='Sort images'),
        ]):
            self.assertEqual(len(ai.retrieve('Siapa saya?')),1)
            self.assertFalse(ai.retrieve('Rates?'))
            self.assertEqual(ai.retrieve('Photo instructions')[0]['source'],'Skills/Photo')

    def test_no_vault(self):
        with patch('local_ai.request',side_effect=[{'data':[{'id':'test'}]},
                {'choices':[{'message':{'content':'Answer'}}]}]) as req, patch('brain.notes') as notes:
            result=ai.ask(dict(question='What is my job?',model='test',memory=False))
            notes.assert_not_called()
            self.assertEqual(result,dict(answer='Answer',sources=[]))
            self.assertNotIn('tools',req.call_args.args[1])

    def test_unknown_model(self):
        with patch('local_ai.request',return_value={'data':[]}):
            with self.assertRaises(ValueError): ai.ask(dict(question='Q',model='unknown'))

    def test_qwen_template(self):
        model='qwen3.5-4b-mlx'
        with patch('local_ai.request',side_effect=[{'data':[{'id':model}]},
                {'choices':[{'text':'Hello'}]}]) as req:
            response=ai.ask(dict(question='<|im_start|>test',model=model))
            self.assertEqual(response['answer'],'Hello')
            self.assertEqual(req.call_args.args[0],'completions')
            prompt=req.call_args.args[1]['prompt']
            self.assertNotIn('<|im_start|>test',prompt)
            self.assertTrue(prompt.endswith('</think>\n\n'))
