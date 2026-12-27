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

class R2Test(unittest.TestCase):
    def _run(self, params):
        resolve_genetic_model(params)
        random.seed(7)
        pop=Population(goal=1,agents=[Organism([Chromosome(
            [random.randint(1,4) for _ in range(20)],[1,2,3,4])])
            for _ in range(4)])
        pop.generation_step(); pop.generation_step()
        return ([o.genome[0].sequence for o in pop.agents],
                len(pop.agents), pop.generation, random.getstate())
    def test_three_way_equivalence(self):
        # golden baseline values established pre-DOSE-05 (DOSE-03)
        unconf=self._run({})
        explicit=self._run({'genetic_model':{'name':'historical','version':'1'}})
        self.assertEqual(unconf,explicit)
        self.assertEqual(unconf[0][-1],
            [2,4,4,1,1,3,3,3,4,4,1,1,3,4,1,1,3,4,3,4])
    def test_context_retained(self):
        from dose import simulation_calls
        params={'genetic_model':{'name':'nope'}}
        with self.assertRaises(GeneticModelError):
            simulation_calls.sequential_simulator(None,params,{},None)
        self.assertNotIn('genetic_model_context',params)
    def test_json_persistence_reconstruct(self):
        import tempfile, json
        from dose import database_calls
        with tempfile.TemporaryDirectory() as d:
            con,cur=database_calls.connect_database(os.path.join(d,'t.db'))
            ctx=resolve_genetic_model(
                {'genetic_model':{'name':'historical','version':'1'}})
            database_calls.db_log_simulation_parameters(con,cur,{
                'starting_time':'t1','simulation_name':'s',
                'genetic_model':{'name':'historical','version':'1'},
                'genetic_model_context':ctx})
            rec=database_calls.db_reconstruct_simulation_parameters(cur,'t1')
            self.assertEqual(rec['genetic_model'],
                             {'name':'historical','version':'1'})
            self.assertEqual(rec['genetic_model_context']['effective'],
                             ctx['effective'])
            e2=resolve_genetic_model(rec)
            self.assertEqual(e2['effective'],ctx['effective'])
            con.close()
    def test_legacy_db_no_genetic_model(self):
        import tempfile
        from dose import database_calls
        with tempfile.TemporaryDirectory() as d:
            con,cur=database_calls.connect_database(os.path.join(d,'t.db'))
            database_calls.db_log_simulation_parameters(con,cur,{
                'starting_time':'t2','simulation_name':'s','world_x':1})
            rec=database_calls.db_reconstruct_simulation_parameters(cur,'t2')
            self.assertNotIn('genetic_model',rec)
            self.assertEqual(resolve_genetic_model(rec)['name'],'historical')
            con.close()

class R3Test(unittest.TestCase):
    def _db_with(self, rows):
        import tempfile
        from dose import database_calls
        tmp=tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup)
        con,cur=database_calls.connect_database(
            os.path.join(tmp.name,'t.db'))
        cur.execute("insert into parameters values ('t','s',"
                    "'simulation_name','s')")
        for k,v in rows:
            cur.execute("insert into parameters values ('t','s',?,?)",(k,v))
        con.commit(); return con,cur,database_calls
    def test_r1_legacy_repr_readable(self):
        con,cur,dc=self._db_with(
            [('genetic_model',"{'name': 'historical', 'version': '1'}")])
        rec=dc.db_reconstruct_simulation_parameters(cur,'t')
        self.assertEqual(resolve_genetic_model(rec)['name'],'historical')
        con.close()
    def test_malformed_raises(self):
        con,cur,dc=self._db_with([('genetic_model','{not valid')])
        with self.assertRaises(Exception):
            dc.db_reconstruct_simulation_parameters(cur,'t')
        con.close()
    def test_non_dict_raises(self):
        con,cur,dc=self._db_with([('genetic_model','[1,2]')])
        with self.assertRaises(ValueError):
            dc.db_reconstruct_simulation_parameters(cur,'t')
        con.close()
    def test_unrelated_dict_keeps_str_repr(self):
        import tempfile
        from dose import database_calls
        with tempfile.TemporaryDirectory() as d:
            con,cur=database_calls.connect_database(os.path.join(d,'t.db'))
            database_calls.db_log_simulation_parameters(con,cur,{
                'starting_time':'t','simulation_name':'s',
                'other':{'a':1},
                'genetic_model':{'name':'historical','version':'1'}})
            rows=dict(cur.execute(
                "select key,value from parameters").fetchall())
            self.assertEqual(rows['other'],"{'a': 1}")
            self.assertEqual(rows['genetic_model'],
                '{"name": "historical", "version": "1"}')
            con.close()
