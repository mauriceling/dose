"""DOSE-05 configuration/resolver tests."""
import os, random, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from dose.genetic import (Chromosome, Organism, Population,
    resolve_genetic_model, GeneticModelError, is_historical)

class ResolveTest(unittest.TestCase):
    def test_absent_defaults_historical(self):
        e=resolve_genetic_model({})
        self.assertEqual((e['name'],e['version']),('historical','1'))
        self.assertTrue(is_historical(e))
    def test_explicit_historical(self):
        e=resolve_genetic_model({'genetic_model':{'name':'historical','version':'1'}})
        self.assertTrue(is_historical(e))
    def test_unsupported_model(self):
        with self.assertRaises(GeneticModelError):
            resolve_genetic_model({'genetic_model':{'name':'bernoulli'}})
    def test_unsupported_version(self):
        with self.assertRaises(GeneticModelError):
            resolve_genetic_model({'genetic_model':{'name':'historical','version':'99'}})
    def test_invalid_type(self):
        with self.assertRaises(GeneticModelError):
            resolve_genetic_model({'genetic_model':'historical'})
    def test_unknown_key(self):
        with self.assertRaises(GeneticModelError):
            resolve_genetic_model({'genetic_model':{'bogus':1}})
    def test_nested_settings_rejected(self):
        with self.assertRaises(GeneticModelError):
            resolve_genetic_model({'genetic_model':{'mutation':{'rate':0.1}}})
    def test_unrelated_params_unaffected(self):
        p={'world_x':3}; resolve_genetic_model(p)
        self.assertEqual(p,{'world_x':3})
    def test_resolution_consumes_no_rng(self):
        random.seed(42); state=random.getstate()
        resolve_genetic_model({'genetic_model':{'name':'historical'}})
        self.assertEqual(random.getstate(),state)
    def test_historical_golden_unchanged(self):
        # Same fixed values as DOSE-03 golden (pre-change baseline)
        resolve_genetic_model({})
        random.seed(7)
        pop=Population(goal=1,agents=[Organism([Chromosome(
            [random.randint(1,4) for _ in range(20)],[1,2,3,4])])
            for _ in range(4)])
        pop.generation_step(); pop.generation_step()
        self.assertEqual(pop.agents[-1].genome[0].sequence,
            [2,4,4,1,1,3,3,3,4,4,1,1,3,4,1,1,3,4,3,4])

if __name__=='__main__': unittest.main()

class R1Test(unittest.TestCase):
    def test_explicit_none_rejected(self):
        with self.assertRaises(GeneticModelError):
            resolve_genetic_model({'genetic_model': None})
    def test_falsey_params_rejected(self):
        for bad in (0, '', []):
            with self.assertRaises(GeneticModelError):
                resolve_genetic_model(bad)
    def test_empty_config_historical(self):
        e=resolve_genetic_model({'genetic_model': {}})
        self.assertEqual(e['effective']['name'],'historical')
    def test_effective_isolation(self):
        e1=resolve_genetic_model({}); e1['effective']['name']='x'
        e2=resolve_genetic_model({})
        self.assertEqual(e2['effective']['name'],'historical')
    def test_sequential_simulator_rejects_invalid_first(self):
        from dose import simulation_calls
        with self.assertRaises(GeneticModelError):
            simulation_calls.sequential_simulator(
                None, {'genetic_model': {'name': 'nope'}}, {}, None)
    def test_persistence_roundtrip(self):
        import tempfile
        from dose import database_calls
        with tempfile.TemporaryDirectory() as d:
            con,cur=database_calls.connect_database(os.path.join(d,'t.db'))
            database_calls.db_log_simulation_parameters(con,cur,{
                'starting_time':'t','simulation_name':'s',
                'genetic_model':{'name':'historical','version':'1'}})
            rows=dict(cur.execute(
                "select key,value from parameters").fetchall())
            self.assertIn('historical',rows['genetic_model'])
            con.close()
