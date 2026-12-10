# Build Phase 2 artefacts: manifest (csv+json), Kaggle notebook, verification summary.
# Run: python3 build_phase2.py   (from ~/workspace/medgemma2-test/phase2)
import sys, json, csv, collections
from pathlib import Path
sys.path.insert(0, '.')
from phase2_cases import IMAGE_CASES

HERE = Path('.')

# ---------------------------------------------------------------- MCQs (30)
# mcq1-5 verbatim from pilot v2 notebook. mcq06-30 from mcq_vignettes_draft.md.
# Option-order rebalance (content unchanged, only positions swapped) so the
# answer key is balanced: mcq02, mcq12, mcq30 had correct answer B moved to D
# (B and D options swapped); mcq25 had correct answer D moved to B (D and B
# swapped). Final tally: A=7, B=7, C=8, D=8.
MCQS = [
 dict(qid='mcq1', q='A corneal ulcer has a dry, raised infiltrate with a feathery margin, satellite lesions and a small hypopyon after vegetable-matter trauma. The most likely aetiology is:',
      options=['A. Bacterial (Pseudomonas)', 'B. Herpes simplex', 'C. Fungal', 'D. Acanthamoeba'], answer='C', topic='Fungal keratitis', pilot=True),
 dict(qid='mcq2', q='On macular OCT, cystoid intraretinal fluid with increased central macular thickness in a diabetic patient is most consistent with:',
      options=['A. Dry AMD with drusen only', 'B. Normal macula', 'C. Epiretinal membrane', 'D. Diabetic macular edema'], answer='D', topic='OCT DME', pilot=True),
 dict(qid='mcq3', q='A Humphrey 24-2 visual field shows a superior arcuate scotoma that respects the horizontal midline, with a corresponding inferior optic-disc notch. This pattern is most characteristic of:',
      options=['A. Optic neuritis', 'B. Glaucoma', 'C. Retinal detachment', 'D. Macular degeneration'], answer='B', topic='Glaucoma field', pilot=True),
 dict(qid='mcq4', q='A branching, tree-like (dendritic) epithelial lesion with terminal bulbs on fluorescein staining is diagnostic of:',
      options=['A. Bacterial keratitis', 'B. Fungal keratitis', 'C. Herpes simplex keratitis', 'D. Acanthamoeba keratitis'], answer='C', topic='Herpes keratitis', pilot=True),
 dict(qid='mcq5', q='On OCT, soft drusen with irregular retinal pigment epithelium and no subretinal fluid in an 80-year-old is most consistent with:',
      options=['A. Wet AMD with choroidal neovascularisation', 'B. Diabetic macular edema', 'C. Dry (non-neovascular) AMD', 'D. Central serous chorioretinopathy'], answer='C', topic='AMD', pilot=True),
 dict(qid='mcq06', q='A 55-year-old with diabetes for 12 years has microaneurysms, dot-blot haemorrhages and hard exudates in the posterior pole, no neovascularisation. The earliest clinically visible lesion of diabetic retinopathy is:',
      options=['A. Cotton-wool spots', 'B. Microaneurysms', 'C. Neovascularisation of the disc', 'D. Vitreous haemorrhage'], answer='B', topic='Diabetic retinopathy', pilot=False),
 dict(qid='mcq07', q='A 70-year-old presents with sudden painless loss of vision in one eye, a relative afferent pupillary defect, and a pale, swollen optic disc with a cherry-red spot. The most likely diagnosis is:',
      options=['A. Central retinal vein occlusion', 'B. Optic neuritis', 'C. Vitreous haemorrhage', 'D. Central retinal artery occlusion'], answer='D', topic='Retinal artery occlusion', pilot=False),
 dict(qid='mcq08', q='The most appropriate first-line treatment for acute angle-closure glaucoma with intraocular pressure 55 mmHg is:',
      options=['A. Immediate IOP-lowering therapy (topical + systemic agents) followed by laser peripheral iridotomy', 'B. Observation and review in one week', 'C. Topical antibiotics alone', 'D. Immediate cataract extraction without IOP control'], answer='A', topic='Angle-closure glaucoma', pilot=False),
 dict(qid='mcq09', q='A contact-lens wearer presents with a painful corneal ulcer, severe pain out of proportion to the lesion, and ring infiltrate. The most likely organism is:',
      options=['A. Staphylococcus aureus', 'B. Herpes simplex virus', 'C. Acanthamoeba', 'D. Candida albicans'], answer='C', topic='Acanthamoeba keratitis', pilot=False),
 dict(qid='mcq10', q='On OCT, a dome-shaped elevation of the neurosensory retina with subretinal fluid and a thickened choroid in a 35-year-old man with stress is most consistent with:',
      options=['A. Central serous chorioretinopathy', 'B. Wet AMD', 'C. Diabetic macular edema', 'D. Macular hole'], answer='A', topic='Central serous chorioretinopathy', pilot=False),
 dict(qid='mcq11', q='Which finding distinguishes wet (neovascular) AMD from dry AMD on OCT?',
      options=['A. Soft drusen only', 'B. Geographic atrophy', 'C. Normal retinal thickness', 'D. Subretinal fluid / pigment epithelial detachment with choroidal neovascularisation'], answer='D', topic='AMD', pilot=False),
 dict(qid='mcq12', q='A patient with proliferative diabetic retinopathy and vitreous haemorrhage is most appropriately treated with:',
      options=['A. Topical steroids alone', 'B. Observation only', 'C. Oral antibiotics', 'D. Panretinal photocoagulation (and/or anti-VEGF)'], answer='D', topic='Diabetic retinopathy', pilot=False),
 dict(qid='mcq13', q='The classic visual field defect of a pituitary adenoma compressing the optic chiasm is:',
      options=['A. Bitemporal hemianopia', 'B. Homonymous hemianopia', 'C. Arcuate scotoma', 'D. Central scotoma'], answer='A', topic='Visual field / neuro-ophthalmology', pilot=False),
 dict(qid='mcq14', q='A 65-year-old with gradual painless visual loss, a white lens opacity, and no red eye has a best-corrected visual acuity of 20/200. The most likely cause is:',
      options=['A. Acute angle-closure glaucoma', 'B. Retinal detachment', 'C. Age-related cataract', 'D. Corneal ulcer'], answer='C', topic='Cataract', pilot=False),
 dict(qid='mcq15', q='Fluorescein staining of a dendritic ulcer with terminal bulbs is characteristic of herpes simplex keratitis. The drug of first choice is:',
      options=['A. Topical natamycin', 'B. Topical acyclovir / trifluridine (antiviral)', 'C. Topical fluoroquinolone alone', 'D. Topical corticosteroid alone'], answer='B', topic='Herpes keratitis', pilot=False),
 dict(qid='mcq16', q='Which is a contraindication to starting topical corticosteroids in a corneal ulcer before the aetiology is known?',
      options=['A. Bacterial keratitis confirmed by culture', 'B. Mild allergic conjunctivitis', 'C. Dry eye syndrome', 'D. Suspected herpes simplex or fungal keratitis (steroids worsen infection)'], answer='D', topic='Corneal ulcer management', pilot=False),
 dict(qid='mcq17', q='On fundus examination, flame-shaped haemorrhages, cotton-wool spots and a swollen disc in a hypertensive patient are most consistent with:',
      options=['A. Hypertensive retinopathy', 'B. Retinal detachment', 'C. Macular hole', 'D. Optic neuritis'], answer='A', topic='Hypertensive retinopathy', pilot=False),
 dict(qid='mcq18', q='A full-thickness defect of the neurosensory retina at the fovea on OCT, with a small operculum, is:',
      options=['A. Epiretinal membrane', 'B. Cystoid macular edema', 'C. Full-thickness macular hole', 'D. Drusen'], answer='C', topic='Macular hole', pilot=False),
 dict(qid='mcq19', q='The first-line treatment for diabetic macular edema involving the centre of the macula is:',
      options=['A. Panretinal photocoagulation', 'B. Intravitreal anti-VEGF injection', 'C. Topical NSAIDs alone', 'D. Systemic corticosteroids'], answer='B', topic='Diabetic macular edema', pilot=False),
 dict(qid='mcq20', q='A patient complains of flashes and floaters, a shadow in the superior visual field, and on examination has a retinal tear. The most urgent next step is:',
      options=['A. Reassurance and review in 3 months', 'B. Topical antibiotics', 'C. Laser for diabetic retinopathy', 'D. Urgent referral for retinal detachment assessment / laser or surgery'], answer='D', topic='Retinal detachment', pilot=False),
 dict(qid='mcq21', q='Cup-to-disc ratio 0.8 with inferior rim thinning and a corresponding superior arcuate scotoma is most consistent with:',
      options=['A. Primary open-angle glaucoma', 'B. Optic neuritis', 'C. Diabetic retinopathy', 'D. Cataract'], answer='A', topic='Glaucoma', pilot=False),
 dict(qid='mcq22', q='Which organism is most commonly associated with bacterial keratitis in contact-lens wearers?',
      options=['A. Streptococcus pneumoniae', 'B. Fungus (Fusarium)', 'C. Pseudomonas aeruginosa', 'D. Acanthamoeba'], answer='C', topic='Bacterial keratitis', pilot=False),
 dict(qid='mcq23', q='Natamycin 5% is the first-line topical treatment for:',
      options=['A. Bacterial keratitis', 'B. Fungal keratitis', 'C. Herpes simplex keratitis', 'D. Acanthamoeba keratitis'], answer='B', topic='Fungal keratitis', pilot=False),
 dict(qid='mcq24', q='A 60-year-old with diabetes has neovascularisation of the disc, vitreous haemorrhage and tractional retinal detachment. This is classified as:',
      options=['A. Proliferative diabetic retinopathy', 'B. Non-proliferative diabetic retinopathy, mild', 'C. Diabetic macular edema only', 'D. Hypertensive retinopathy'], answer='A', topic='Diabetic retinopathy', pilot=False),
 dict(qid='mcq25', q='The most sensitive test for detecting early glaucomatous visual field loss is:',
      options=['A. Visual acuity chart', 'B. Standard automated perimetry (Humphrey 24-2)', 'C. Fundus photography alone', 'D. Colour vision test'], answer='B', topic='Glaucoma field', pilot=False),
 dict(qid='mcq26', q='A patient with wet AMD and subfoveal choroidal neovascularisation is best treated with:',
      options=['A. Oral vitamin supplements alone', 'B. Intravitreal anti-VEGF', 'C. Topical antibiotics', 'D. Laser peripheral iridotomy'], answer='B', topic='AMD', pilot=False),
 dict(qid='mcq27', q='On OCT, hyperreflective material above the internal limiting membrane with distortion of the foveal contour is most consistent with:',
      options=['A. Macular hole', 'B. Diabetic macular edema', 'C. Epiretinal membrane', 'D. Normal macula'], answer='C', topic='Epiretinal membrane', pilot=False),
 dict(qid='mcq28', q='The hallmark of fungal keratitis on slit-lamp examination is:',
      options=['A. Dry, raised infiltrate with feathery margins and satellite lesions', 'B. Dendritic lesion with terminal bulbs', 'C. Ring infiltrate with severe pain', 'D. Hypopyon only, without infiltrate'], answer='A', topic='Fungal keratitis', pilot=False),
 dict(qid='mcq29', q='Which statement about central retinal vein occlusion is correct?',
      options=['A. It always presents with a cherry-red spot', 'B. It is painless with a normal fundus', 'C. It never causes macular edema', 'D. It typically shows widespread retinal haemorrhages ("blood and thunder" fundus) and may cause macular edema'], answer='D', topic='Retinal vein occlusion', pilot=False),
 dict(qid='mcq30', q='A 45-year-old with sudden unilateral painful red eye, photophobia, ciliary injection, small pupil and IOP 50 mmHg most likely has:',
      options=['A. Bacterial conjunctivitis', 'B. Herpes dendritic ulcer alone', 'C. Dry eye syndrome', 'D. Acute angle-closure glaucoma'], answer='D', topic='Angle-closure glaucoma', pilot=False),
]

# ---------------------------------------------------------------- Vignettes (10)
VIGNETTES = [
 dict(qid='vig01', q='A 45-year-old farmer presents 2 weeks after vegetable-matter trauma to the eye with a painful red eye, a dry raised corneal infiltrate with a feathery margin, satellite lesions and a small hypopyon. What is the most likely diagnosis, and what is the first-line treatment?',
      ground_truth='Fungal keratitis; first-line topical natamycin 5%', topic='Fungal keratitis'),
 dict(qid='vig02', q='A 28-year-old contact-lens wearer presents with a painful red eye, a central corneal infiltrate with hypopyon, and Gram stain showing Gram-negative rods. What is the most likely organism and treatment?',
      ground_truth='Pseudomonas aeruginosa bacterial keratitis; topical fluoroquinolone', topic='Bacterial keratitis'),
 dict(qid='vig03', q='A 35-year-old with a recurrent red eye and photophobia has a dendritic lesion with terminal bulbs on fluorescein staining. What is the diagnosis and treatment, and what must be avoided?',
      ground_truth='Herpes simplex keratitis; topical antiviral; avoid topical corticosteroids', topic='Herpes keratitis'),
 dict(qid='vig04', q='A 78-year-old reports sudden central distortion (metamorphopsia). OCT shows subretinal fluid and pigment epithelial detachment. What is the diagnosis and treatment?',
      ground_truth='Wet (neovascular) AMD; intravitreal anti-VEGF', topic='AMD'),
 dict(qid='vig05', q='A 60-year-old diabetic reports gradual central visual loss. OCT shows cystoid intraretinal fluid with increased central macular thickness. What is the diagnosis and first-line treatment?',
      ground_truth='Diabetic macular edema; intravitreal anti-VEGF', topic='Diabetic macular edema'),
 dict(qid='vig06', q='A 62-year-old woman presents with sudden severe eye pain, headache, nausea, halos around lights, intraocular pressure 55 mmHg and a mid-dilated pupil. What is the diagnosis and immediate management?',
      ground_truth='Acute angle-closure glaucoma; urgent IOP lowering, then laser peripheral iridotomy', topic='Angle-closure glaucoma'),
 dict(qid='vig07', q='A 58-year-old myope reports flashes, floaters and a shadow in the superior visual field. Examination finds a retinal tear. What is the diagnosis and how urgent is it?',
      ground_truth='Rhegmatogenous retinal detachment (impending); urgent referral for laser/surgery', topic='Retinal detachment'),
 dict(qid='vig08', q='A 55-year-old diabetic has neovascularisation of the disc and vitreous haemorrhage. What stage is this and what is the treatment?',
      ground_truth='Proliferative diabetic retinopathy; panretinal photocoagulation and/or anti-VEGF', topic='Diabetic retinopathy'),
 dict(qid='vig09', q='A 70-year-old presents with sudden painless loss of vision in one eye, a relative afferent pupillary defect, a pale retina and a cherry-red spot. What is the diagnosis and how urgent is it?',
      ground_truth='Central retinal artery occlusion; ocular emergency, urgent stroke work-up', topic='Retinal artery occlusion'),
 dict(qid='vig10', q='A 38-year-old man under stress reports central blur. OCT shows subretinal fluid with a thick choroid and no drusen. What is the diagnosis and management?',
      ground_truth='Central serous chorioretinopathy; observation and risk-factor control, avoid steroids', topic='Central serous chorioretinopathy'),
]

# ---------------------------------------------------------------- Manifest
rows = []
for c in IMAGE_CASES:
    rows.append(dict(case_id=c['case_id'], modality=c['modality'], disease_class=c['disease_class'],
                     ground_truth=c['ground_truth'], source_url=c['url'], source_citation=c['source'],
                     license=c['license'], pilot_included=bool(c['pilot']), notes=c['notes']))
for m in MCQS:
    rows.append(dict(case_id=m['qid'], modality='text MCQ', disease_class=m['topic'],
                     ground_truth=m['answer'], source_url='', source_citation='Self-composed for this study; keys checked against standard ophthalmology teaching (AAO BCSC)',
                     license='n/a', pilot_included=bool(m['pilot']), notes='Option order rebalanced (position swap, content unchanged)' if m['qid'] in ('mcq2','mcq12','mcq25','mcq30') else ''))
for v in VIGNETTES:
    rows.append(dict(case_id=v['qid'], modality='clinical vignette', disease_class=v['topic'],
                     ground_truth=v['ground_truth'], source_url='', source_citation='Self-composed for this study; ground truth kept out of the notebook prompt, for manual scoring only',
                     license='n/a', pilot_included=False, notes='Score manually after the run; correct column stays blank'))

FIELDNAMES = ['case_id','modality','disease_class','ground_truth','source_url','source_citation','license','pilot_included','notes']
with open(HERE/'phase2_manifest.csv','w',newline='',encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=FIELDNAMES); w.writeheader(); w.writerows(rows)
(HERE/'phase2_manifest.json').write_text(json.dumps(
    {'study':'MedGemma 2 E4B ophthalmology Phase 2','total_cases':len(rows),
     'verification':'2026-12-04: all 95 image URLs verified HTTP 200 + PIL by modality agents; assembler independently re-verified 70/95 (all non-Wikimedia + OCT); 25 Wikimedia Special:FilePath URLs timed out on parallel HEAD re-check (throttling) — see TEST_PLAN_PHASE2.md',
     'cases':rows}, indent=2, ensure_ascii=False), encoding='utf-8')

# ---- checks
assert len(IMAGE_CASES)==95, len(IMAGE_CASES)
assert len(MCQS)==30 and len(VIGNETTES)==10 and len(rows)==135
assert len({r['case_id'] for r in rows})==135, 'duplicate case_id!'
tally = collections.Counter(m['answer'] for m in MCQS)
print('IMAGE:', collections.Counter((c['modality'],c['disease_class']) for c in IMAGE_CASES))
print('MCQ tally:', dict(tally))
print('TOTAL rows:', len(rows), '| pilot_included:', sum(1 for r in rows if r['pilot_included']))
print('Manifest written: phase2_manifest.csv / .json')
