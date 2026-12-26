"""DOSE-03 compatibility regression tests (DOSE-D01).

Characterises CURRENT behaviour incl. confirmed defects. Source
revision a0d6fa2. Run: python -m unittest discover -s tests -v
"""
import os, random, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from dose.genetic import (Chromosome, Organism, Population, crossover,
                          population_constructor)
from dose import register_machine, ragaraja

class RepresentationTest(unittest.TestCase):
    def test_gen01_defaults(self):
        c = Chromosome([1,2],[1,2]); self.assertEqual(c.background_mutation,0.0001)
        o = Organism(); self.assertEqual(o.genome[0].sequence,[0])
        self.assertEqual(o.status['vitality'],100.0); self.assertIsNone(o.status['identity'])
    def test_gen02_clone_independence(self):
        o=Organism([Chromosome([1,2],[1,2])]); c=o.clone()
        c.genome[0].sequence[0]=2; self.assertEqual(o.genome[0].sequence[0],1)

class MutationTest(unittest.TestCase):
    def test_mut01_count_truncation(self):
        random.seed(1); c=Chromosome([1]*50,[2]); c.rmutate('point',0.01)
        self.assertEqual(c.sequence,[1]*50)  # int(0.0101*49)=0
    def test_mut02_terminal_exclusion(self):
        hits=set()
        for s in range(200):
            random.seed(s); c=Chromosome([1]*10,[2]); c.rmutate('point',1.0)
            hits.update(i for i,x in enumerate(c.sequence) if x==2)
        self.assertEqual(max(hits),7)
    def test_mut03_silent_substitution_possible(self):
        # k=2 events at seed 1 both draw base 1: sequence unchanged
        random.seed(1); c=Chromosome([1]*200,[1,2]); c.rmutate('point',0.01)
        self.assertEqual(c.sequence,[1]*200)
    def test_mut04_kmutate_current_outputs(self):
        c=Chromosome(list('ABCDEF'),'ABCDEF'); c.kmutate('invert',start=1,end=4)
        self.assertEqual(c.sequence,list('ADCBB CDEF'.replace(' ','')))
        c=Chromosome(list('ABCDEF'),'ABCDEF'); c.kmutate('insert',start=1,sequence='XY')
        self.assertEqual(c.sequence,list('AYXBCDEF'))
    def test_mut05_delete_crash(self):
        random.seed(1); c=Chromosome([1]*20,[1,2])
        with self.assertRaises(IndexError): c.rmutate('delete',1.0)
    def test_mut06_partial_scheme_noop(self):
        o=Organism([Chromosome([1]*100,[2])]); o.mutation_scheme(type='point')
        self.assertEqual(o.genome[0].sequence,[1]*100)

class CrossoverTest(unittest.TestCase):
    def test_xo01_equal(self):
        n1,n2=crossover(Chromosome([1]*4,[1,2]),Chromosome([2]*4,[1,2]),2)
        self.assertEqual(n1.sequence,[1,1,2,2]); self.assertEqual(n2.sequence,[2,2,1,1])
    def test_xo02_unequal(self):
        n1,n2=crossover(Chromosome([1]*5,[1,2]),Chromosome([2]*3,[1,2]),4)
        self.assertEqual((len(n1.sequence),len(n2.sequence)),(4,4))
    def test_xo03_aliasing(self):
        a=Chromosome([1]*5,[1,2]); b=Chromosome([2]*3,[1,2])
        n1,n2=crossover(a,b,99); self.assertIs(n1,a); self.assertIs(n2,b)

class ReproductionPopulationTest(unittest.TestCase):
    def test_rep01_mating(self):
        random.seed(1)
        pop=Population(goal=1,agents=[Organism([Chromosome([1]*10,[1,2]),Chromosome([2]*10,[1,2])]) for _ in range(4)])
        pop.mating(); self.assertEqual(len(pop.agents),8)
        self.assertEqual(len(pop.agents[-1].genome),1)
        self.assertIsNone(pop.agents[-1].status['parents'])
    def test_pop01_doubling(self):
        random.seed(1)
        pop=Population(goal=1,agents=[Organism([Chromosome([1]*20,[1,2])]) for _ in range(30)])
        sizes=[]
        for _ in range(3): pop.generation_step(); sizes.append(len(pop.agents))
        self.assertEqual(sizes,[60,120,240]); self.assertEqual(pop.generation,3)
    def test_pop02_truncation_threshold(self):
        pop=Population(goal=1,agents=[Organism([Chromosome([i%2]*10,[0,1])]) for i in range(10)])
        pop.prepopulation_control(); self.assertEqual(len(pop.agents),10)
        pop=Population(goal=1,agents=[Organism([Chromosome([i%2]*10,[0,1])]) for i in range(100)])
        pop.prepopulation_control(); self.assertEqual(len(pop.agents),50)
    def test_pop03_constructor_crash(self):
        with self.assertRaises(ValueError): population_constructor()
    def test_pop04_empty_crash(self):
        pop=Population(goal=1,agents=[])
        with self.assertRaises(ZeroDivisionError): pop.generation_step()

class RagarajaTest(unittest.TestCase):
    def test_rag01_selfmod_nonfunctional(self):
        for src in ('029','049','030029'):
            out=register_machine.interpret(src,ragaraja.ragaraja,3,[],[7]*30,30,1000)
            # unchanged content; rollback path returns it as list
            self.assertEqual(''.join(out[4]),src)
    def test_rag02_unknown_instruction(self):
        out=register_machine.interpret('999',ragaraja.ragaraja,3,[],[0]*30,30,1000)
        self.assertEqual(out[4],'999')

@unittest.skipUnless(sys.version_info[:2]==(3,12),
    'golden values pinned to Python 3.12 random stream')
class GoldenTest(unittest.TestCase):
    def test_sim01_seeded_golden(self):
        # Fixed expected values from baseline experiment 2026-12-26,
        # Python 3.12, seed 7, 4 organisms x 20 bases, 2 generations.
        # Detects changes in RNG consumption, mating, mutation timing.
        random.seed(7)
        pop=Population(goal=1,agents=[Organism([Chromosome(
            [random.randint(1,4) for _ in range(20)],[1,2,3,4])])
            for _ in range(4)])
        r1=pop.generation_step()
        self.assertEqual((len(pop.agents),pop.generation),(8,1))
        self.assertEqual(pop.agents[-1].genome[0].sequence,
            [1,4,1,2,3,3,2,2,2,1,3,4,3,4,3,1,1,4,2,3])
        r2=pop.generation_step()
        self.assertEqual((len(pop.agents),pop.generation),(16,2))
        self.assertAlmostEqual(r2['average fitness'],2.56875)
        self.assertEqual(pop.agents[-1].genome[0].sequence,
            [2,4,4,1,1,3,3,3,4,4,1,1,3,4,1,1,3,4,3,4])

if __name__=='__main__': unittest.main()
