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

    def test_review_budget(self):
        with patch.object(ai, "models", return_value=["test"]), patch.object(
            ai, "complete", return_value="Check attribution [NEEDS_HELP]"
        ), patch.object(ai, "retrieve") as retrieve:
            body = dict(model="test", question="x"*2400, memory=False)
            with self.assertRaises(ValueError):
                ai.ask(body)
            body["action"] = "reviewTask"
            self.assertTrue(ai.ask(body)["needsHelp"])
            retrieve.assert_not_called()
            body["question"] += "x"
            with self.assertRaises(ValueError):
                ai.ask(body)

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

    def test_interpret_selected_only(self):
        notes=[('Sample','Campaign review'),('Private','Unrelated confidential text')]
        with patch('brain.records',return_value=notes) as records, patch('brain.save') as save, \
                patch('local_ai.models',return_value=['test']), \
                patch('local_ai.request',return_value={'choices':[{'message':{'content':'Pengamatan'}}]}) as req:
            result=ai.interpret(dict(sources=['Sample'],language='id',model='test',correction='Read only'))
            self.assertEqual(result,dict(answer='Pengamatan',sources=['Sample']))
            records.assert_called_once_with('Skills')
            save.assert_not_called()
            messages=req.call_args.args[1]['messages']
            self.assertIn('Bahasa Indonesia',messages[0]['content'])
            self.assertIn('Campaign review',messages[1]['content'])
            self.assertIn('Read only',messages[1]['content'])
            self.assertNotIn('confidential',str(messages))

    def test_bad_sources(self):
        with patch('brain.records',return_value=[('A','a'),('B','b'*4001)]),patch('local_ai.request') as req:
            for sources in [[],['A','A'],['B'],['../Memory'],['X']*5,None]:
                with self.assertRaises(ValueError):
                    ai.interpret(dict(sources=sources,model='test',language='en'))
            req.assert_not_called()

    def test_new_skill(self):
        import tempfile,brain
        from pathlib import Path
        with tempfile.TemporaryDirectory() as tmp,patch('brain.VAULT',Path(tmp)):
            brain.init()
            brain.save('Skills','Sample campaign')
            original=brain.notes()[0]
            brain.queue('remember','Skills','# SOP campaign\n\nCheck budget')
            self.assertIn(original,brain.notes())
            self.assertEqual(len(brain.notes()),2)
