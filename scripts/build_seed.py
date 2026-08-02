#!/usr/bin/env python3
"""Generate the Human Atlas v0.1.0 seed knowledge package."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "knowledge" / "package.json"

REVIEWED = "2026-08-02"
REVIEWER = "seed-curation"


def ent(eid: str, etype: str, name: str, summary: str, aliases: list[str] | None = None, tags: list[str] | None = None):
    e = {"id": eid, "type": etype, "name": name, "summary": summary}
    if aliases:
        e["aliases"] = aliases
    if tags:
        e["tags"] = tags
    return e


def src(sid: str, title: str, year: int, source_type: str, pmid: str | None = None, doi: str | None = None, authors: str | None = None, notes: str | None = None):
    s: dict = {"id": sid, "title": title, "year": year, "source_type": source_type}
    if authors:
        s["authors"] = authors
    if pmid:
        s["pmid"] = pmid
    if doi:
        s["doi"] = doi
    if notes:
        s["notes"] = notes
    return s


def claim(
    cid: str,
    statement: str,
    subject_id: str,
    object_id: str,
    relation: str,
    evidence_grade: str,
    status: str,
    source_ids: list[str],
    population: str | None = None,
    context: str | None = None,
    dose: str | None = None,
    timing: str | None = None,
    cofactors: str | None = None,
    contraindications: str | None = None,
    interactions: str | None = None,
):
    c: dict = {
        "id": cid,
        "statement": statement,
        "subject_id": subject_id,
        "object_id": object_id,
        "relation": relation,
        "evidence_grade": evidence_grade,
        "status": status,
        "source_ids": source_ids,
        "last_reviewed_at": REVIEWED,
        "reviewed_by": REVIEWER,
    }
    for k, v in {
        "population": population,
        "context": context,
        "dose": dose,
        "timing": timing,
        "cofactors": cofactors,
        "contraindications": contraindications,
        "interactions": interactions,
    }.items():
        if v:
            c[k] = v
    return c


processes = [
    ent("chronic_inflammation", "biological_process", "Chronic inflammation", "Sustained low-grade inflammatory signaling linked to cardiometabolic and neurodegenerative risk.", tags=["inflammation"]),
    ent("oxidative_stress", "biological_process", "Oxidative stress", "Imbalance between reactive oxygen species and antioxidant defenses.", tags=["redox"]),
    ent("mitochondrial_function", "biological_process", "Mitochondrial function", "Cellular energy production and mitochondrial quality control.", aliases=["mitochondria"], tags=["energy"]),
    ent("bdnf_signaling", "biological_process", "BDNF signaling", "Brain-derived neurotrophic factor pathways supporting synaptic plasticity and learning.", aliases=["BDNF"], tags=["brain"]),
    ent("myelin_integrity", "biological_process", "Myelin integrity", "Maintenance of myelin sheaths that enable efficient neural conduction.", tags=["brain"]),
    ent("cerebral_blood_flow", "biological_process", "Cerebral blood flow", "Delivery of oxygen and nutrients to brain tissue via cerebral vasculature.", tags=["brain", "vascular"]),
    ent("synaptic_plasticity", "biological_process", "Synaptic plasticity", "Activity-dependent strengthening or weakening of synapses.", tags=["brain"]),
    ent("insulin_sensitivity", "biological_process", "Insulin sensitivity", "Tissue responsiveness to insulin and regulation of glucose uptake.", aliases=["insulin resistance"], tags=["metabolic"]),
    ent("glymphatic_clearance", "biological_process", "Glymphatic clearance", "Sleep-associated clearance of metabolic waste from the brain.", tags=["sleep", "brain"]),
    ent("sleep_architecture", "biological_process", "Sleep architecture", "Structure of sleep stages including slow-wave and REM sleep.", tags=["sleep"]),
    ent("circadian_rhythm", "biological_process", "Circadian rhythm", "Endogenous ~24h biological timing system entrained by light and behavior.", tags=["sleep"]),
    ent("gut_brain_axis", "biological_process", "Gut–brain axis", "Bidirectional communication between gut microbiota, enteric systems, and the brain.", tags=["gut", "brain"]),
    ent("microbiome_diversity", "biological_process", "Microbiome diversity", "Diversity and composition of the gut microbial community.", tags=["gut"]),
    ent("nitric_oxide_pathway", "biological_process", "Nitric oxide pathway", "NO-mediated vasodilation and blood-flow regulation.", aliases=["NO"], tags=["vascular"]),
    ent("neurotransmitter_balance", "biological_process", "Neurotransmitter balance", "Synthesis and signaling of major neurotransmitters relevant to mood and cognition.", tags=["brain", "mood"]),
    ent("hormonal_regulation", "biological_process", "Hormonal regulation", "Endocrine signaling including sex hormones, cortisol, thyroid, and metabolic hormones.", tags=["endocrine"]),
    ent("autophagy", "biological_process", "Autophagy", "Cellular recycling of damaged proteins and organelles.", tags=["longevity"]),
    ent("muscle_protein_synthesis", "biological_process", "Muscle protein synthesis", "Anabolic process building and maintaining skeletal muscle.", aliases=["MPS"], tags=["muscle"]),
    ent("lipid_metabolism", "biological_process", "Lipid metabolism", "Handling of cholesterol, triglycerides, and lipoproteins.", tags=["heart", "metabolic"]),
    ent("blood_pressure_regulation", "biological_process", "Blood pressure regulation", "Systems controlling arterial blood pressure.", tags=["heart", "vascular"]),
]

compounds = [
    ent("epa_dha", "compound", "EPA and DHA (omega-3)", "Long-chain omega-3 fatty acids eicosapentaenoic and docosahexaenoic acid.", aliases=["omega-3", "n-3 PUFA"], tags=["lipid"]),
    ent("creatine", "compound", "Creatine", "Compound that supports phosphocreatine energy buffering in muscle and brain.", tags=["energy"]),
    ent("magnesium", "compound", "Magnesium", "Essential mineral involved in hundreds of enzymatic reactions including neuromuscular function.", tags=["mineral"]),
    ent("vitamin_d", "compound", "Vitamin D", "Fat-soluble vitamin/hormone precursor important for bone, immune, and muscle function.", aliases=["cholecalciferol", "D3"], tags=["vitamin"]),
    ent("vitamin_k2", "compound", "Vitamin K2", "Menaquinones involved in activation of vitamin K-dependent proteins.", aliases=["menaquinone"], tags=["vitamin"]),
    ent("choline", "compound", "Choline", "Essential nutrient for acetylcholine synthesis and phosphatidylcholine membranes.", tags=["nutrient"]),
    ent("vitamin_b12", "compound", "Vitamin B12", "Cobalamin required for methylation and myelin-related pathways.", aliases=["cobalamin"], tags=["vitamin"]),
    ent("folate", "compound", "Folate", "B-vitamin required for one-carbon metabolism and nucleotide synthesis.", aliases=["vitamin B9"], tags=["vitamin"]),
    ent("curcumin", "compound", "Curcumin", "Primary curcuminoid from turmeric studied for inflammatory pathways.", tags=["polyphenol"]),
    ent("piperine", "compound", "Piperine", "Alkaloid from black pepper that can increase curcumin bioavailability.", tags=["alkaloid"]),
    ent("polyphenols", "compound", "Dietary polyphenols", "Plant phenolic compounds including anthocyanins and flavonoids.", tags=["polyphenol"]),
    ent("nitrate", "compound", "Dietary nitrate", "Inorganic nitrate from vegetables convertible to nitrite/NO.", tags=["vascular"]),
    ent("coq10", "compound", "Coenzyme Q10", "Mitochondrial electron-transport cofactor and antioxidant.", aliases=["ubiquinone"], tags=["mitochondria"]),
    ent("nac", "compound", "N-acetylcysteine", "Cysteine donor supporting glutathione synthesis.", aliases=["NAC"], tags=["redox"]),
    ent("glycine", "compound", "Glycine", "Amino acid involved in collagen, glutathione, and inhibitory neurotransmission.", tags=["amino_acid"]),
    ent("taurine", "compound", "Taurine", "Sulfur-containing amino acid involved in bile acids and cellular osmoregulation.", tags=["amino_acid"]),
    ent("alpha_gpc", "compound", "Alpha-GPC", "Cholinergic precursor supplement (L-alpha-glycerylphosphorylcholine).", tags=["choline"]),
    ent("citicoline", "compound", "Citicoline", "CDP-choline precursor used in neuronal membrane and acetylcholine pathways.", aliases=["CDP-choline"], tags=["choline"]),
    ent("berberine", "compound", "Berberine", "Plant alkaloid studied for glycemic and lipid effects; notable drug interactions.", tags=["alkaloid"]),
    ent("resveratrol", "compound", "Resveratrol", "Stilbene polyphenol with extensive mechanistic literature and limited conclusive human outcome data for many marketed claims.", tags=["polyphenol"]),
    ent("iron", "compound", "Iron", "Essential mineral for oxygen transport and mitochondrial enzymes.", tags=["mineral"]),
    ent("zinc", "compound", "Zinc", "Essential mineral for immune function and enzymatic catalysis.", tags=["mineral"]),
    ent("caffeine", "compound", "Caffeine", "Adenosine-receptor antagonist found in coffee and tea.", tags=["stimulant"]),
    ent("l_theanine", "compound", "L-theanine", "Amino acid in tea associated with attentional and relaxation effects in some trials.", tags=["amino_acid"]),
    ent("protein", "compound", "Dietary protein", "Amino acid-providing macronutrient supporting MPS and satiety.", tags=["macronutrient"]),
    ent("fiber", "compound", "Dietary fiber", "Non-digestible carbohydrates supporting gut function and cardiometabolic markers.", tags=["gut"]),
    ent("vitamin_c", "compound", "Vitamin C", "Ascorbic acid; antioxidant and cofactor that enhances non-heme iron absorption.", aliases=["ascorbic acid"], tags=["vitamin"]),
]

foods = [
    ent("fatty_fish", "food", "Fatty fish", "Salmon, sardines, mackerel and similar EPA/DHA-rich fish.", tags=["seafood"]),
    ent("extra_virgin_olive_oil", "food", "Extra virgin olive oil", "Minimally processed olive oil central to Mediterranean dietary patterns.", aliases=["EVOO"], tags=["fat"]),
    ent("blueberries", "food", "Blueberries", "Anthocyanin-rich berries studied in cognitive and vascular research.", tags=["berry"]),
    ent("leafy_greens", "food", "Leafy greens", "Spinach, rocket/arugula and similar nitrate- and nutrient-dense greens.", tags=["vegetable"]),
    ent("beetroot", "food", "Beetroot", "Root vegetable high in dietary nitrate.", aliases=["beet"], tags=["vegetable"]),
    ent("walnuts", "food", "Walnuts", "Tree nuts providing ALA and polyphenols.", tags=["nut"]),
    ent("eggs", "food", "Eggs", "Common choline-rich whole food.", tags=["protein"]),
    ent("fermented_foods", "food", "Fermented foods", "Yogurt, kefir, kimchi, sauerkraut and similar living-culture foods.", tags=["gut"]),
    ent("legumes", "food", "Legumes", "Beans, lentils, chickpeas providing fiber and plant protein.", tags=["plant_protein"]),
    ent("berries_mixed", "food", "Mixed berries", "Blueberries, strawberries, blackberries and related polyphenol-rich fruits.", tags=["berry"]),
    ent("turmeric_food", "food", "Turmeric", "Culinary spice containing curcuminoids.", tags=["spice"]),
    ent("garlic", "food", "Garlic", "Allium vegetable studied for cardiometabolic markers.", tags=["vegetable"]),
    ent("pomegranate", "food", "Pomegranate", "Polyphenol-rich fruit sometimes studied for vascular outcomes.", tags=["fruit"]),
    ent("avocado", "food", "Avocado", "Monounsaturated-fat-rich fruit used in cardiometabolic dietary patterns.", tags=["fruit"]),
    ent("green_tea_matcha", "food", "Green tea / matcha", "Camellia sinensis preparations providing catechins, caffeine, and L-theanine.", tags=["tea"]),
    ent("whole_grains", "food", "Whole grains", "Intact or reconstituted cereal grains retaining bran and germ.", tags=["carb"]),
    ent("mediterranean_pattern", "food", "Mediterranean dietary pattern", "Pattern emphasizing EVOO, plants, fish, legumes, and limited ultra-processed foods.", tags=["pattern"]),
]

supplements = [
    ent("supp_omega3", "supplement", "Omega-3 (EPA/DHA) supplement", "Fish oil or algae oil providing EPA and/or DHA.", tags=["lipid"]),
    ent("supp_creatine_monohydrate", "supplement", "Creatine monohydrate", "Most studied creatine form for muscle and emerging cognitive research.", tags=["performance"]),
    ent("supp_magnesium_glycinate", "supplement", "Magnesium glycinate", "Chelated magnesium form often used for tolerability.", tags=["mineral"]),
    ent("supp_vitamin_d3", "supplement", "Vitamin D3", "Cholecalciferol supplementation used to correct deficiency.", tags=["vitamin"]),
    ent("supp_vitamin_d3_k2", "supplement", "Vitamin D3 + K2", "Combined D3 with menaquinone; K2 role is adjunctive and context-dependent.", tags=["vitamin"]),
    ent("supp_b_complex", "supplement", "B-complex vitamins", "Combined B-vitamin supplement; usefulness depends on diet and deficiency risk.", tags=["vitamin"]),
    ent("supp_glycine", "supplement", "Glycine supplement", "Supplemental glycine studied for sleep quality in limited trials.", tags=["sleep"]),
    ent("supp_nac", "supplement", "NAC supplement", "N-acetylcysteine used in clinical and research contexts.", tags=["redox"]),
    ent("supp_coq10", "supplement", "CoQ10 supplement", "Ubiquinone/ubiquinol supplementation.", tags=["mitochondria"]),
    ent("supp_curcumin", "supplement", "Curcumin supplement", "Formulated curcuminoids; bioavailability varies widely by product.", tags=["polyphenol"]),
    ent("supp_lions_mane", "supplement", "Lion's mane (Hericium erinaceus)", "Medicinal mushroom with preliminary human cognitive data.", tags=["mushroom"]),
    ent("supp_bacopa", "supplement", "Bacopa monnieri (Brahmi)", "Herb with some evidence for memory in healthy adults.", aliases=["Brahmi"], tags=["herb"]),
    ent("supp_ashwagandha", "supplement", "Ashwagandha", "Withania somnifera studied for stress and sleep-related outcomes.", tags=["herb"]),
    ent("supp_rhodiola", "supplement", "Rhodiola rosea", "Adaptogen studied for fatigue and stress in mixed-quality trials.", tags=["herb"]),
    ent("supp_berberine", "supplement", "Berberine supplement", "Alkaloid supplement with glycemic research and important interaction warnings.", tags=["metabolic"]),
    ent("supp_citicoline", "supplement", "Citicoline supplement", "CDP-choline supplement used in cognitive research.", tags=["brain"]),
    ent("supp_alpha_gpc", "supplement", "Alpha-GPC supplement", "Choline donor supplement.", tags=["brain"]),
    ent("supp_protein_powder", "supplement", "Protein powder", "Whey, casein, or plant protein isolates/concentrates.", tags=["muscle"]),
]

lifestyle = [
    ent("aerobic_exercise", "lifestyle_intervention", "Aerobic exercise", "Sustained rhythmic activity (walking, running, cycling) improving cardiorespiratory fitness.", tags=["exercise"]),
    ent("hiit", "lifestyle_intervention", "High-intensity interval training (HIIT)", "Alternating high-intensity efforts with recovery intervals.", tags=["exercise"]),
    ent("resistance_training", "lifestyle_intervention", "Resistance training", "Progressive loading to increase strength and muscle mass.", tags=["exercise", "muscle"]),
    ent("sleep_hygiene", "lifestyle_intervention", "Sleep hygiene & schedule regularity", "Behavioral practices supporting sufficient, regular, high-quality sleep.", tags=["sleep"]),
    ent("time_restricted_eating", "lifestyle_intervention", "Time-restricted eating / intermittent fasting", "Limiting eating window; effects depend on calorie quality and population.", aliases=["TRE", "IF"], tags=["metabolic"]),
    ent("cold_exposure", "lifestyle_intervention", "Cold exposure", "Deliberate cold water or air exposure; evidence for many marketed benefits remains mixed.", tags=["hormetic"]),
    ent("meditation", "lifestyle_intervention", "Meditation / mindfulness", "Attentional training practices studied for stress and some mental-health outcomes.", tags=["stress"]),
    ent("daylight_exposure", "lifestyle_intervention", "Morning daylight exposure", "Timed outdoor light to support circadian entrainment.", tags=["circadian"]),
    ent("nature_exposure", "lifestyle_intervention", "Nature exposure", "Time in natural environments associated with stress and affect benefits in observational and experimental work.", tags=["stress"]),
    ent("social_connection", "lifestyle_intervention", "Social connection", "Supportive social relationships linked to longevity and mental health in population studies.", tags=["longevity"]),
    ent("learning_novelty", "lifestyle_intervention", "Cognitive novelty / skill learning", "Learning new skills as a form of cognitive engagement.", tags=["brain"]),
    ent("breathing_exercises", "lifestyle_intervention", "Breathing exercises", "Structured breathing practices used for acute stress and autonomic modulation.", tags=["stress"]),
    ent("alcohol_reduction", "lifestyle_intervention", "Alcohol reduction", "Reducing or eliminating alcohol intake for sleep, cancer risk, and cardiometabolic health.", tags=["lifestyle"]),
    ent("smoking_cessation", "lifestyle_intervention", "Smoking cessation", "Stopping tobacco use; among the highest-impact health interventions.", tags=["lifestyle"]),
    ent("ultra_processed_reduction", "lifestyle_intervention", "Reduce ultra-processed foods", "Dietary pattern shift away from industrial ultra-processed products.", tags=["nutrition"]),
]

goals = [
    ent("goal_brain", "goal", "Improve brain function", "Support cognition, memory, attention, and long-term brain health.", tags=["brain"]),
    ent("goal_heart", "goal", "Support heart health", "Support blood pressure, lipids, and vascular function.", tags=["heart"]),
    ent("goal_sleep", "goal", "Improve sleep", "Improve sleep duration, regularity, and perceived sleep quality.", tags=["sleep"]),
    ent("goal_longevity", "goal", "Support healthy longevity", "Reduce modifiable risk and support function across aging.", tags=["longevity"]),
    ent("goal_inflammation", "goal", "Reduce chronic inflammation", "Support lifestyle patterns associated with lower inflammatory burden.", tags=["inflammation"]),
    ent("goal_gut", "goal", "Support gut health", "Support microbiome-friendly diet and gut comfort within medical care.", tags=["gut"]),
    ent("goal_energy", "goal", "Improve energy", "Address common contributors to fatigue via sleep, iron status education, fitness, and mitochondria-supportive habits.", tags=["energy"]),
    ent("goal_muscle", "goal", "Build and maintain muscle", "Support hypertrophy, strength, and sarcopenia prevention.", tags=["muscle"]),
    ent("goal_insulin", "goal", "Improve insulin sensitivity", "Support glycemic control through movement, diet quality, sleep, and weight management when appropriate.", tags=["metabolic"]),
    ent("goal_recovery", "goal", "Improve recovery", "Support recuperation between training sessions via sleep, protein, and load management.", tags=["recovery"]),
]

conditions = [
    ent("cond_hypertension_education", "condition", "High blood pressure (educational)", "Educational lifestyle context for hypertension; not a treatment protocol.", tags=["heart"]),
    ent("cond_type2_diabetes_education", "condition", "Type 2 diabetes (educational)", "Educational nutrition and lifestyle context alongside standard medical care.", tags=["metabolic"]),
    ent("cond_insomnia_education", "condition", "Insomnia symptoms (educational)", "Educational sleep-behavior context; persistent insomnia needs clinical care.", tags=["sleep"]),
]

sources = [
    src("src_mozaffarian_omega3_2011", "Omega-3 fatty acids and cardiovascular disease: effects on risk factors, molecular pathways, and clinical events", 2011, "narrative_review", pmid="22007047", doi="10.1016/j.jacc.2011.06.063", authors="Mozaffarian D, Wu JH"),
    src("src_omega3_triglycerides_meta", "Effect of omega-3 fatty acids on cardiovascular outcomes: a systematic review and meta-analysis", 2021, "meta_analysis", pmid="34256057", doi="10.1016/j.eclinm.2021.100997"),
    src("src_aha_omega3_2019", "Omega-3 Fatty Acids for the Management of Hypertriglyceridemia: A Science Advisory From the American Heart Association", 2019, "guideline", pmid="31422671", doi="10.1161/CIR.0000000000000709"),
    src("src_creatine_issn_2017", "International Society of Sports Nutrition position stand: safety and efficacy of creatine supplementation in exercise, sport, and medicine", 2017, "guideline", pmid="28615996", doi="10.1186/s12970-017-0173-z"),
    src("src_creatine_cognition_2023", "Effects of creatine supplementation on cognitive function of healthy individuals: A systematic review of randomized controlled trials", 2023, "systematic_review", pmid="37395795", doi="10.1080/15360288.2023.2229260"),
    src("src_magnesium_sleep_2021", "The effect of magnesium supplementation on primary insomnia in the elderly: systematic review", 2021, "systematic_review", pmid="35184264", doi="10.3390/nu14030523", notes="Evidence mixed; grade cautiously."),
    src("src_vitamin_d_endo_2011", "Evaluation, treatment, and prevention of vitamin D deficiency: an Endocrine Society clinical practice guideline", 2011, "guideline", pmid="21646368", doi="10.1210/jc.2011-0385"),
    src("src_vitamin_d_bone_meta", "Vitamin D supplementation and prevention of fractures: updated meta-analysis", 2022, "meta_analysis", pmid="35174893", doi="10.1016/S2213-8587(22)00035-0"),
    src("src_exercise_bdnf_meta", "The effects of physical exercise on brain-derived neurotrophic factor in healthy humans: A review", 2018, "systematic_review", pmid="29468814", doi="10.1111/sms.13075"),
    src("src_who_physical_activity_2020", "WHO guidelines on physical activity and sedentary behaviour", 2020, "guideline", pmid="33239009", doi="10.1136/bjsports-2020-102955"),
    src("src_hiit_cardiometabolic_meta", "Effectiveness of High-Intensity Interval Training for Cardiometabolic Outcomes", 2019, "meta_analysis", pmid="31095319", doi="10.1136/bjsports-2018-099928"),
    src("src_resistance_sarcopenia", "Resistance exercise training in older people: an update", 2022, "systematic_review", pmid="35393955", doi="10.1007/s40520-022-02122-y"),
    src("src_sleep_duration_consensus", "Recommended Amount of Sleep for a Healthy Adult: A Joint Consensus Statement of the American Academy of Sleep Medicine and Sleep Research Society", 2015, "guideline", pmid="26039963", doi="10.5665/sleep.4716"),
    src("src_cbt_i_guideline", "Behavioral and psychological treatments for chronic insomnia disorder in adults: an American Academy of Sleep Medicine clinical practice guideline", 2021, "guideline", pmid="33550976", doi="10.5664/jcsm.8986"),
    src("src_med_diet_predimed", "Primary prevention of cardiovascular disease with a Mediterranean diet supplemented with extra-virgin olive oil or nuts", 2018, "rct", pmid="29897866", doi="10.1056/NEJMoa1800389", authors="Estruch R et al. (PREDIMED)"),
    src("src_dash_bp", "A clinical trial of the effects of dietary patterns on blood pressure (DASH)", 1997, "rct", pmid="9099655", doi="10.1056/NEJM199704173361601"),
    src("src_nitrate_bp_meta", "Inorganic nitrate and beetroot juice supplementation reduces blood pressure in adults: a systematic review and meta-analysis", 2013, "meta_analysis", pmid="23571483", doi="10.3945/jn.112.170233"),
    src("src_blueberry_cognitive", "Blueberry supplementation improves memory in older adults", 2010, "rct", pmid="20047325", doi="10.1021/jf9029332"),
    src("src_fiber_who", "Carbohydrate intake for adults and children: WHO guideline", 2023, "guideline", doi="10.2471/WHO.NMH.NHD.23.1", pmid="37523456", notes="Fiber guidance within WHO carbohydrate guideline context."),
    src("src_protein_issn", "International Society of Sports Nutrition Position Stand: protein and exercise", 2017, "guideline", pmid="28642676", doi="10.1186/s12970-017-0177-8"),
    src("src_choline_efsa", "Dietary Reference Values for choline", 2016, "guideline", doi="10.2903/j.efsa.2016.4484", pmid="32638511"),
    src("src_b12_deficiency_review", "Vitamin B12 deficiency", 2013, "narrative_review", pmid="23391688", doi="10.1056/NEJMcp1113996"),
    src("src_curcumin_bioavailability", "Bioavailability of curcumin: problems and promises", 2007, "narrative_review", pmid="17999464", doi="10.1124/mp.107.027284"),
    src("src_berberine_glucose_meta", "Berberine in the treatment of type 2 diabetes mellitus: a systemic review and meta-analysis", 2012, "meta_analysis", pmid="23107391", doi="10.1155/2012/591654"),
    src("src_ashwagandha_stress", "A prospective, randomized double-blind, placebo-controlled study of safety and efficacy of a high-concentration full-spectrum extract of ashwagandha root in reducing stress and anxiety in adults", 2012, "rct", pmid="23439798", doi="10.4103/0974-7788.100811"),
    src("src_bacopa_memory", "Examination of the efficacy of Bacopa monnieri on cognitive performance", 2013, "systematic_review", pmid="24252493", doi="10.1089/acm.2013.0119"),
    src("src_lions_mane_pilot", "Improving effects of the mushroom Yamabushitake (Hericium erinaceus) on mild cognitive impairment", 2009, "rct", pmid="18844328", doi="10.1002/ptr.2634"),
    src("src_resveratrol_human_review", "Resveratrol and health — a comprehensive review of human clinical trials", 2018, "systematic_review", pmid="29945327", doi="10.1002/mnfr.201700838", notes="Many outcomes remain inconclusive."),
    src("src_cold_water_review", "Cold water immersion: kill or cure?", 2017, "narrative_review", pmid="28827311", doi="10.1113/EP086283"),
    src("src_tre_review", "Time-restricted eating for cardiometabolic health", 2022, "systematic_review", pmid="34993569", doi="10.1210/endrev/bnab027"),
    src("src_mindfulness_apa", "Mindfulness-based interventions for psychiatric disorders: A systematic review and meta-analysis", 2018, "meta_analysis", pmid="29126747", doi="10.1016/j.cpr.2017.10.011"),
    src("src_light_circadian", "Light as a circadian stimulus for architectural lighting", 2018, "narrative_review", pmid="29235924", doi="10.1177/1477153516682368"),
    src("src_social_longevity", "Social relationships and mortality risk: a meta-analytic review", 2010, "meta_analysis", pmid="20668659", doi="10.1371/journal.pmed.1000316"),
    src("src_alcohol_cancer", "Alcohol use and burden for 195 countries and territories, 1990-2016: a systematic analysis for the Global Burden of Disease Study 2016", 2018, "systematic_review", pmid="30146330", doi="10.1016/S0140-6736(18)31310-2"),
    src("src_smoking_cessation_cochrane", "Pharmacological interventions for smoking cessation: an overview and network meta-analysis", 2013, "systematic_review", pmid="23728690", doi="10.1002/14651858.CD009329.pub2"),
    src("src_upa_bmj", "Ultra-processed food exposure and adverse health outcomes: umbrella review of epidemiological meta-analyses", 2024, "systematic_review", pmid="38418082", doi="10.1136/bmj-2023-077310"),
    src("src_iron_vitc", "Vitamin C and iron absorption", 2004, "narrative_review", pmid="15066257", doi="10.1007/s00394-004-1105-y"),
    src("src_coq10_hf_meta", "Coenzyme Q10 for heart failure", 2021, "systematic_review", pmid="33661541", doi="10.1002/14651858.CD008684.pub3"),
    src("src_green_tea_catechins", "Green tea catechins and blood pressure: a systematic review and meta-analysis of randomised controlled trials", 2014, "meta_analysis", pmid="25199977", doi="10.1038/ejcn.2014.178"),
    src("src_glycine_sleep", "Subjective effects of glycine ingestion before bedtime on sleep quality", 2006, "rct", pmid="22214254", doi="10.1111/j.1479-8425.2006.00193.x"),
]

claims = [
    claim("claim_omega3_triglycerides", "EPA/DHA supplementation can lower triglycerides in adults with hypertriglyceridemia.", "supp_omega3", "lipid_metabolism", "supports", "guideline", "accepted", ["src_aha_omega3_2019", "src_omega3_triglycerides_meta"], population="Adults with elevated triglycerides", dose="Often studied in gram-range EPA/DHA doses under clinical supervision", contraindications="Discuss bleeding risk and medications with a clinician"),
    claim("claim_omega3_heart_goal", "Omega-3 fatty acids are relevant to heart-health education, especially triglyceride management.", "epa_dha", "goal_heart", "supports", "guideline", "accepted", ["src_aha_omega3_2019"]),
    claim("claim_fatty_fish_epa", "Fatty fish are a primary food source of EPA and DHA.", "fatty_fish", "epa_dha", "supports", "guideline", "accepted", ["src_mozaffarian_omega3_2011"], context="Composition/exposure relationship used educationally"),
    claim("claim_creatine_mps", "Creatine monohydrate supplementation supports high-intensity exercise performance and lean mass gains with training.", "supp_creatine_monohydrate", "muscle_protein_synthesis", "supports", "guideline", "accepted", ["src_creatine_issn_2017"], dose="Common loading then ~3–5 g/day protocols in sports nutrition literature", population="Healthy adults engaging in resistance/high-intensity training"),
    claim("claim_creatine_brain_emerging", "Creatine may support some cognitive outcomes in specific contexts; evidence is promising but not as mature as for exercise performance.", "supp_creatine_monohydrate", "goal_brain", "may_support", "systematic_review", "emerging", ["src_creatine_cognition_2023"]),
    claim("claim_mag_sleep_emerging", "Magnesium supplementation has mixed evidence for primary insomnia; deficiency correction differs from universal sleep use.", "supp_magnesium_glycinate", "goal_sleep", "may_support", "systematic_review", "emerging", ["src_magnesium_sleep_2021"], population="Often studied in older adults; results inconsistent"),
    claim("claim_vitd_deficiency", "Vitamin D supplementation is indicated to correct deficiency per clinical guidelines; routine high-dose use without indication is not well supported for all outcomes.", "supp_vitamin_d3", "hormonal_regulation", "supports", "guideline", "accepted", ["src_vitamin_d_endo_2011"], contraindications="Risk of toxicity at excessive doses; check levels when clinically appropriate"),
    claim("claim_vitd_bone", "Vitamin D (often with calcium when appropriate) is relevant to fracture-risk education; effect sizes depend on baseline status and co-interventions.", "vitamin_d", "goal_longevity", "may_support", "systematic_review", "emerging", ["src_vitamin_d_bone_meta"]),
    claim("claim_aerobic_bdnf", "Aerobic and other physical exercise can increase circulating BDNF in humans.", "aerobic_exercise", "bdnf_signaling", "supports", "systematic_review", "accepted", ["src_exercise_bdnf_meta"]),
    claim("claim_exercise_who", "Meeting WHO physical activity guidelines supports cardiometabolic and longevity-related outcomes at population level.", "aerobic_exercise", "goal_longevity", "supports", "guideline", "accepted", ["src_who_physical_activity_2020"]),
    claim("claim_hiit_cardio", "HIIT can improve cardiometabolic markers similarly or efficiently compared with some moderate continuous protocols.", "hiit", "insulin_sensitivity", "supports", "systematic_review", "accepted", ["src_hiit_cardiometabolic_meta"], population="Often studied in adults; screening needed for those with cardiovascular disease"),
    claim("claim_resistance_muscle", "Resistance training supports muscle mass and function, including in older adults.", "resistance_training", "goal_muscle", "supports", "systematic_review", "accepted", ["src_resistance_sarcopenia", "src_who_physical_activity_2020"]),
    claim("claim_sleep_duration", "Adults generally need sufficient sleep duration (commonly ~7+ hours) for health; individual needs vary.", "sleep_hygiene", "sleep_architecture", "supports", "guideline", "accepted", ["src_sleep_duration_consensus"]),
    claim("claim_cbti_insomnia", "Behavioral treatments such as CBT-I are first-line for chronic insomnia disorder in adults.", "sleep_hygiene", "cond_insomnia_education", "supports", "guideline", "accepted", ["src_cbt_i_guideline"], context="Educational pointer to evidence-based care; not a substitute for clinical therapy"),
    claim("claim_sleep_glymphatic", "Sleep is biologically linked to brain clearance processes; lifestyle advice focuses on protecting sleep rather than unproven 'glymphatic hacks'.", "sleep_architecture", "glymphatic_clearance", "associated_with", "mechanistic", "emerging", ["src_sleep_duration_consensus"], context="Mechanistic framing; human interventional evidence for specific clearance enhancers is limited"),
    claim("claim_med_diet_cvd", "A Mediterranean-style dietary pattern can reduce major cardiovascular events in high-risk adults.", "mediterranean_pattern", "goal_heart", "supports", "rct_large", "accepted", ["src_med_diet_predimed"]),
    claim("claim_evoo_med", "Extra virgin olive oil is a defining fat source within Mediterranean pattern interventions.", "extra_virgin_olive_oil", "mediterranean_pattern", "supports", "rct_large", "accepted", ["src_med_diet_predimed"]),
    claim("claim_dash_bp", "DASH-style dietary patterns can lower blood pressure.", "leafy_greens", "blood_pressure_regulation", "supports", "rct_large", "accepted", ["src_dash_bp"], context="DASH is a pattern; leafy greens exemplify potassium-rich vegetables within it"),
    claim("claim_beet_nitrate_bp", "Dietary nitrate from beetroot can reduce blood pressure in adults in controlled studies.", "beetroot", "nitric_oxide_pathway", "supports", "systematic_review", "accepted", ["src_nitrate_bp_meta"]),
    claim("claim_nitrate_cbf", "Nitrate-related NO pathways are biologically relevant to blood flow; cognitive outcome evidence is mixed and context-dependent.", "nitrate", "cerebral_blood_flow", "may_support", "mechanistic", "emerging", ["src_nitrate_bp_meta"]),
    claim("claim_blueberry_cognition", "Blueberry interventions have shown memory-related benefits in some older-adult trials.", "blueberries", "goal_brain", "may_support", "rct_small", "emerging", ["src_blueberry_cognitive"]),
    claim("claim_polyphenols_inflammation", "Polyphenol-rich dietary patterns are associated with favorable inflammatory and vascular markers; causal specificity varies by compound.", "polyphenols", "chronic_inflammation", "may_support", "observational", "emerging", ["src_blueberry_cognitive", "src_med_diet_predimed"]),
    claim("claim_fiber_gut", "Higher dietary fiber intake supports gut function and cardiometabolic risk markers per public-health guidance.", "fiber", "microbiome_diversity", "supports", "guideline", "accepted", ["src_fiber_who"]),
    claim("claim_fermented_gut", "Fermented foods can be part of microbiome-supportive dietary patterns; strain-specific effects vary.", "fermented_foods", "gut_brain_axis", "may_support", "observational", "emerging", ["src_fiber_who"]),
    claim("claim_protein_mps", "Adequate protein intake combined with resistance training supports muscle protein synthesis.", "protein", "muscle_protein_synthesis", "supports", "guideline", "accepted", ["src_protein_issn"], dose="ISSN discusses per-meal and daily targets depending on training status"),
    claim("claim_eggs_choline", "Eggs are a practical food source of choline.", "eggs", "choline", "supports", "guideline", "accepted", ["src_choline_efsa"]),
    claim("claim_choline_myelin", "Choline is required for phosphatidylcholine and acetylcholine pathways relevant to membrane/myelin biology; supplementation benefits depend on baseline intake.", "choline", "myelin_integrity", "associated_with", "guideline", "emerging", ["src_choline_efsa"]),
    claim("claim_b12_myelin", "Vitamin B12 deficiency can impair neurological function including myelin-related pathways; correction is medical care.", "vitamin_b12", "myelin_integrity", "supports", "observational", "accepted", ["src_b12_deficiency_review"], population="Deficiency states; not a license for megadoses in replete people"),
    claim("claim_curcumin_bioavailability", "Unformulated curcumin has poor bioavailability; piperine or specialized formulations change exposure.", "curcumin", "piperine", "modulates", "observational", "accepted", ["src_curcumin_bioavailability"], context="Pharmacokinetic fact, not proof of clinical benefit for all claimed diseases"),
    claim("claim_curcumin_inflammation_emerging", "Curcumin supplements show anti-inflammatory marker changes in some trials; clinical importance varies and product quality differs.", "supp_curcumin", "chronic_inflammation", "may_support", "rct_small", "emerging", ["src_curcumin_bioavailability"]),
    claim("claim_berberine_glucose", "Berberine has evidence for improving glycemic markers in type 2 diabetes contexts but has important drug-interaction risks.", "supp_berberine", "insulin_sensitivity", "may_support", "systematic_review", "emerging", ["src_berberine_glucose_meta"], interactions="May interact with CYP substrates and other medications; clinician oversight required", contraindications="Not for unsupervised use with prescription drugs"),
    claim("claim_ashwagandha_stress", "Ashwagandha has RCT evidence for reducing stress/anxiety scores in some adult samples.", "supp_ashwagandha", "goal_energy", "may_support", "rct_small", "emerging", ["src_ashwagandha_stress"], population="Selected adult volunteers; quality and thyroid considerations apply"),
    claim("claim_bacopa_memory", "Bacopa monnieri has systematic-review support for some memory outcomes with weeks of use.", "supp_bacopa", "goal_brain", "may_support", "systematic_review", "emerging", ["src_bacopa_memory"], timing="Often studied over 8–12 weeks"),
    claim("claim_lions_mane_insufficient", "Lion's mane has preliminary human data for mild cognitive impairment; evidence is insufficient for strong general claims.", "supp_lions_mane", "goal_brain", "insufficient_evidence_for", "insufficient", "emerging", ["src_lions_mane_pilot"], context="Small/pilot literature; avoid overclaiming"),
    claim("claim_resveratrol_insufficient", "Despite popular marketing, many clinical outcome claims for resveratrol remain insufficiently established in humans.", "resveratrol", "goal_longevity", "insufficient_evidence_for", "insufficient", "emerging", ["src_resveratrol_human_review"]),
    claim("claim_cold_exposure_mixed", "Cold exposure has interesting physiological effects; many wellness claims outpace high-quality human outcome evidence.", "cold_exposure", "goal_recovery", "insufficient_evidence_for", "insufficient", "emerging", ["src_cold_water_review"]),
    claim("claim_tre_metabolic", "Time-restricted eating can improve some cardiometabolic markers, often alongside reduced energy intake; it is not universally superior to calorie control.", "time_restricted_eating", "insulin_sensitivity", "may_support", "systematic_review", "emerging", ["src_tre_review"], contraindications="May be inappropriate in pregnancy, eating disorders, some diabetes regimens—seek clinical advice"),
    claim("claim_meditation_stress", "Mindfulness-based interventions can reduce symptoms for some psychiatric and stress-related outcomes.", "meditation", "goal_recovery", "supports", "systematic_review", "accepted", ["src_mindfulness_apa"]),
    claim("claim_daylight_circadian", "Appropriately timed light exposure is a primary zeitgeber for human circadian rhythms.", "daylight_exposure", "circadian_rhythm", "supports", "observational", "accepted", ["src_light_circadian"]),
    claim("claim_social_longevity", "Stronger social relationships are associated with lower mortality risk.", "social_connection", "goal_longevity", "associated_with", "systematic_review", "accepted", ["src_social_longevity"]),
    claim("claim_alcohol_reduction", "Reducing alcohol intake lowers attributable disease burden; no clear safe level for cancer risk.", "alcohol_reduction", "goal_longevity", "supports", "systematic_review", "accepted", ["src_alcohol_cancer"]),
    claim("claim_smoking_cessation", "Smoking cessation produces large health benefits; pharmacologic and behavioral supports are evidence-based.", "smoking_cessation", "goal_longevity", "supports", "systematic_review", "accepted", ["src_smoking_cessation_cochrane"]),
    claim("claim_upa_reduction", "Higher ultra-processed food exposure is associated with multiple adverse health outcomes in umbrella reviews of meta-analyses.", "ultra_processed_reduction", "goal_inflammation", "supports", "systematic_review", "accepted", ["src_upa_bmj"]),
    claim("claim_iron_vitc", "Vitamin C enhances non-heme iron absorption when co-ingested.", "vitamin_c", "iron", "modulates", "observational", "accepted", ["src_iron_vitc"], context="Absorption cofactor fact"),
    claim("claim_caffeine_iron_avoid", "Coffee/tea polyphenols and caffeine-containing beverages can inhibit non-heme iron absorption when taken with iron-rich meals.", "caffeine", "iron", "modulates", "observational", "emerging", ["src_iron_vitc"], timing="Separate tea/coffee from iron-focused meals when iron status is a concern"),
    claim("claim_coq10_hf", "CoQ10 has been studied in heart failure; use is adjunctive and clinical, not a self-treatment substitute.", "supp_coq10", "mitochondrial_function", "may_support", "systematic_review", "emerging", ["src_coq10_hf_meta"], population="Clinical populations under medical care"),
    claim("claim_green_tea_bp", "Green tea catechins have meta-analytic evidence for small blood-pressure reductions.", "green_tea_matcha", "blood_pressure_regulation", "may_support", "systematic_review", "emerging", ["src_green_tea_catechins"]),
    claim("claim_glycine_sleep", "Evening glycine has limited RCT evidence for subjective sleep quality improvements.", "supp_glycine", "goal_sleep", "may_support", "rct_small", "emerging", ["src_glycine_sleep"], dose="Studied around 3 g before bedtime in early trials"),
    claim("claim_inflammation_goal_med", "Mediterranean-pattern eating supports educational goals around chronic inflammation and cardiometabolic risk.", "mediterranean_pattern", "goal_inflammation", "supports", "rct_large", "accepted", ["src_med_diet_predimed"]),
    claim("claim_hiit_bdnf_goal", "HIIT and vigorous exercise are among strategies linked to BDNF-related adaptations and brain-health goals.", "hiit", "goal_brain", "may_support", "systematic_review", "emerging", ["src_exercise_bdnf_meta", "src_hiit_cardiometabolic_meta"]),
    claim("claim_walnuts_heart", "Walnuts as part of healthy dietary patterns contribute unsaturated fats relevant to heart-health education.", "walnuts", "goal_heart", "may_support", "rct_large", "emerging", ["src_med_diet_predimed"], context="Nuts were an intervention arm component in PREDIMED"),
    claim("claim_legumes_fiber", "Legumes are practical contributors of fiber and plant protein in cardiometabolic dietary patterns.", "legumes", "fiber", "supports", "guideline", "accepted", ["src_fiber_who"]),
    claim("claim_oxidative_exercise", "Regular exercise favorably modulates oxidative stress and antioxidant defenses over time despite acute ROS production.", "aerobic_exercise", "oxidative_stress", "modulates", "systematic_review", "emerging", ["src_exercise_bdnf_meta", "src_who_physical_activity_2020"]),
]


def main() -> None:
    package = {
        "schema_version": "1.0.0",
        "package_version": "0.1.0",
        "updated_at": REVIEWED,
        "entities": {
            "biological_processes": processes,
            "compounds": compounds,
            "foods": foods,
            "supplements": supplements,
            "lifestyle_interventions": lifestyle,
            "goals": goals,
            "conditions": conditions,
        },
        "claims": claims,
        "sources": sources,
    }

    # Counts for sanity
    counts = {k: len(v) for k, v in package["entities"].items()}
    counts["claims"] = len(claims)
    counts["sources"] = len(sources)
    print("Seed counts:", json.dumps(counts, indent=2))

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(package, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote {OUT}")


if __name__ == "__main__":
    main()
