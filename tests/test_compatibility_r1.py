"""DOSE-03-R1: boundaries, lifecycle order, ecology, persistence."""
import os, random, sys, tempfile, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from dose.genetic import Chromosome, Organism, Population, crossover
from dose import simulation_calls, database_calls

def org(v): return Organism([Chromosome([v]*10,[0,1,2])])

class BoundaryTest(unittest.TestCase):
    def test_pop21_22(self):
        # 22 orgs: 11 fit(2) 11 unfit(0); temp=11 not >21 -> unchanged
        pop=Population(goal=1,agents=[org(2)]*11+[org(0)]*11)
        pop.prepopulation_control(); self.assertEqual(len(pop.agents),22)
        # 44 orgs: temp=22 >21 -> culled to 22
        pop=Population(goal=1,agents=[org(2)]*22+[org(0)]*22)
        pop.prepopulation_control(); self.assertEqual(len(pop.agents),22)
    def test_pop2001_cap_ineffective(self):
        # temp=2002 >2001 triggers resample to 2000, then len(temp)>21
        # overwrites agents=temp: cap has no effect (confirmed defect)
        random.seed(1)
        pop=Population(goal=1,agents=[org(2)]*2002+[org(0)]*2002)
        pop.prepopulation_control(); self.assertEqual(len(pop.agents),2002)
    def test_xo_exact_unequal(self):
        n1,n2=crossover(Chromosome([1]*5,[1,2]),Chromosome([2]*3,[1,2]),4)
        self.assertEqual(n1.sequence,[1,1,1,1]); self.assertEqual(n2.sequence,[2,2,2,1])
        n1,n2=crossover(Chromosome([1]*4,[1,2]),Chromosome([2]*4,[1,2]),0)
        self.assertEqual(n1.sequence,[2]*4); self.assertEqual(n2.sequence,[1]*4)

class OrderTest(unittest.TestCase):
    def test_step_order(self):
        calls=[]
        class F:
            def __getattr__(self,n):
                def f(*a): calls.append(n); return 'r'
                return f
        pop=Population(goal=1,agents=[org(1)]); pop.generation=1
        simulation_calls.step({'p':pop},'p',F())
        self.assertEqual(calls,['prepopulation_control','mutation_scheme',
            'fitness','mating','postpopulation_control','generation_events',
            'fitness','population_report'])
        self.assertEqual(pop.generation,2)
    def test_generation_step_mutates_after_mating(self):
        # offspring exist before mutation: size doubles, gen increments
        random.seed(3)
        pop=Population(goal=1,agents=[org(1) for _ in range(4)])
        pop.generation_step()
        self.assertEqual((len(pop.agents),pop.generation),(8,1))

class EcologyTest(unittest.TestCase):
    def test_eco01_getargspec_crash_py312(self):
        # eco_cell_iterator uses inspect.getargspec (removed 3.11):
        # ecological cycle cannot run on Python >=3.11 as-is
        class F:
            def ecoregulate(self,w): pass
            def update_ecology(self,w): pass
        params={'world_x':1,'world_y':1,'world_z':1}
        with self.assertRaises(AttributeError):
            simulation_calls.simulate_one_cycle(F(),params,{},object(),0)

class PersistenceTest(unittest.TestCase):
    def test_per01_temp_db_schema(self):
        with tempfile.TemporaryDirectory() as d:
            con,cur=database_calls.connect_database(os.path.join(d,'t.db'))
            tables={r[0] for r in cur.execute(
                "select name from sqlite_master where type='table'")}
            self.assertTrue({'parameters','organisms','world',
                             'miscellaneous'}<=tables)
            con.close()

class IsolationTest(unittest.TestCase):
    def test_rng_state_restore(self):
        random.seed(99); state=random.getstate(); expected=random.random()
        random.setstate(state); self.assertEqual(random.random(),expected)

if __name__=='__main__': unittest.main()
