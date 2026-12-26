"""DOSE-03-R2 targeted gap closure."""
import inspect, os, random, sys, tempfile, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from dose.genetic import Chromosome, Organism, Population
from dose import database_calls, simulation_calls

def org(v): return Organism([Chromosome([v]*10,[0,1,2])])
def pop_survivors(n):
    return Population(goal=1, agents=[org(2)]*n + [org(0)]*n)

class ThresholdTest(unittest.TestCase):
    def test_21_survivors_unchanged(self):
        p=pop_survivors(21); p.prepopulation_control()
        self.assertEqual(len(p.agents),42)
    def test_22_survivors_culled(self):
        p=pop_survivors(22); p.prepopulation_control()
        self.assertEqual(len(p.agents),22)
        self.assertTrue(all(a.fitness()==2.0 for a in p.agents))
    def test_2001_survivors(self):
        p=pop_survivors(2001); p.prepopulation_control()
        self.assertEqual(len(p.agents),2001)
    def test_2002_survivors_cap_ineffective(self):
        random.seed(1); p=pop_survivors(2002); p.prepopulation_control()
        self.assertEqual(len(p.agents),2002)

class PersistenceRoundTripTest(unittest.TestCase):
    def test_parameters_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            con,cur=database_calls.connect_database(os.path.join(d,'t.db'))
            params={'starting_time':'2026-12-26-1','simulation_name':'sim1',
                    'population_names':['pop_01','pop_02'],
                    'chromosome_bases':['A','T'],'world_x':3,
                    'background_mutation':0.05}
            database_calls.db_log_simulation_parameters(con,cur,params)
            rows=dict(cur.execute("select key,value from parameters").fetchall())
            self.assertEqual(rows['population_names'],'pop_01|pop_02')
            self.assertEqual(rows['chromosome_bases'],'A|T')
            self.assertEqual(rows['world_x'],'3')
            self.assertEqual(rows['background_mutation'],'0.05')
            con.close()

class RngIsolationTest(unittest.TestCase):
    def test_state_preserved_and_repeatable(self):
        random.seed(123); state=random.getstate()
        def run():
            random.seed(7); return [random.random() for _ in range(3)]
        self.assertEqual(run(),run())
        random.setstate(state)
        self.assertEqual(random.getstate()[1][:3], state[1][:3])

class MutationTimingTest(unittest.TestCase):
    def test_offspring_mutated_after_mating(self):
        mutated=[]
        orig=Organism.mutation_scheme
        Organism.mutation_scheme=lambda self,*a,**k: mutated.append(id(self))
        try:
            random.seed(3)
            parents=[org(1) for _ in range(4)]
            parent_ids={id(p) for p in parents}
            pop=Population(goal=1,agents=parents)
            pop.generation_step()
        finally:
            Organism.mutation_scheme=orig
        self.assertEqual(len(pop.agents),8)
        self.assertEqual(len(mutated),8)  # parents + newborn offspring
        self.assertTrue(parent_ids <= set(mutated))
        self.assertEqual(pop.generation,1)

class EcologyCycleTest(unittest.TestCase):
    def test_simulate_one_cycle_orchestration(self):
        # Test-local shim for inspect.getargspec (removed in 3.11);
        # production code untouched, other failures still surface.
        if not hasattr(inspect,'getargspec'):
            inspect.getargspec=lambda f:(list(inspect.signature(f).parameters),None,None,None)
            self.addCleanup(delattr,inspect,'getargspec')
        calls=[]
        class F:
            def __getattr__(self,n):
                def f(*a): calls.append(n); return 'report'
                return f
        params={'world_x':1,'world_y':1,'world_z':1,
                'interpret_chromosome':False,'eco_buried_frequency':100,
                'fossilized_frequency':100,'print_frequency':100,'directory':'','simulation_name':'s'}
        pop=Population(goal=1,agents=[org(1)])
        simulation_calls.simulate_one_cycle(F(),params,{'p':pop},object(),1)
        self.assertEqual(calls[0],'ecoregulate')
        for expected in ('update_ecology','update_local','report',
                         'organism_movement','organism_location',
                         'other_operations'):
            self.assertIn(expected,calls)
        self.assertLess(calls.index('ecoregulate'),calls.index('update_ecology'))
        self.assertLess(calls.index('organism_movement'),
                        calls.index('organism_location'))

if __name__=='__main__': unittest.main()
