import fs from 'node:fs/promises';
import {PresentationFile,FileBlob} from '@oai/artifact-tool';
const p=await PresentationFile.importPptx(await FileBlob.load('presentation/source/dec05.pptx'));
const notes=(await fs.readFile('presentation/speaker_notes.md','utf8')).split(/^## /m).slice(1);
const edits=[
{8:'TypeCare raised first-choice accuracy on all three models. On TIGER it fixed 403 first choices and lost 40.',28:'Components',29:'Which component improves the first suggestion?'},
{22:'Benchmarks',24:'3 models',25:'Two Python benchmarks',27:'Full evaluation sets'},
{}, {9:'All 2,687 cases count. The 51 cases without final rankings count as misses.'},{},{},
{56:'Starting ranks were reconstructed after processing. Candidate indexing remains a limitation.'},
{3:'Table 7 comparison  ·  Eight separate runs and one reused result  ·  Exact match (%)',19:'78.82 / 87.53 / 88.76',23:'81.28 / 86.45 / 88.35',28:'64.76 / 73.28 / 75.14',32:'76.18 / 82.36 / 83.62',35:'69.82 / 80.28 / 82.66',41:'77.99 / 79.89 / 80.33',44:'75.42 / 79.11 / 82.22',46:'Both (reused)',48:'80.04 / 82.19 / 82.87',51:'Switches approximate Table 7. TypeT5 Both reuses the main run. Environment equivalence is unknown.'},
{1:'4. CONCLUSIONS',2:'Where TypeCare helped',3:'All three models gained at Top-1. The size of the gain depended on the model and configuration.',4:'FINDINGS',6:'First-choice accuracy',7:'Largest gain on TIGER: +13.5 points.',9:'Component choice',10:'TypeGen did best with Augment alone.',12:'Recovered candidates',13:'237 of 469 missing TIGER answers appeared.',14:'LIMITATIONS',16:'Rank history',17:'Initial order was reconstructed.',19:'Shared processing',20:'Switches only approximate Table 7.',22:'Runtime loss',23:'TypeT5 Both reused a prior run.',25:'NEXT EXPERIMENT',26:'Freeze candidates before processing and trace TypeGen losses by repository.',27:'Replication lesson: save per-case inputs, checkpoint each run and record the exact environment.'}
];
for(const [i,s] of p.slides.items.entries()){
 for(const [key,value] of Object.entries(edits[i])){
  const sh=s.shapes.items[Number(key)]; console.log(i+1,key,sh.text.toString().slice(0,35),'->',value.slice(0,35));sh.text.replace(sh.text.toString(),value);
 }
 s.speakerNotes.text=notes[i].trim()+'\n\nEvidence: executed notebook cells '+['19, 22, 25, 32, 44','4–16, 39–44','19','16, 32','41–44','44','12, 22, 25','50–54','19, 22, 25, 44, 54'][i]+'. Paper: https://doi.org/10.1145/3744916.3773213';
}
await (await PresentationFile.exportPptx(p)).save(process.argv[2] || 'presentation/rebuilt.pptx')
