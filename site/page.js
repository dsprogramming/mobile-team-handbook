// Draws the terminals and the branch pictures of both language versions.
// The terminal texts are real output of the handbook 0.6.0, so they are the same in every language.
{
const S={
en:{inMain:'in main',merged:'Merged',open:'open',copy:'Copy',copied:'Copied',failed:'Failed',time:'Time on GitHub: ',caps:['Start: 3 open, and only #1 targets main','#1 is in main, but #2 still targets its old branch','#2 now targets main','#2 is in main, #3 still targets the old branch','#3 now targets main','Done: 0 open, everything is in main']},
uk:{inMain:'у main',merged:'Злито',open:'відкрито',copy:'Копіювати',copied:'Скопійовано',failed:'Не вдалося',time:'Час на GitHub: ',caps:['Початок: 3 відкриті, на main націлено лише #1','#1 у main, але #2 ще націлено на його стару гілку','#2 переведено на main','#2 у main, а #3 ще націлено на стару гілку','#3 переведено на main','Готово: 0 відкритих, усе в main']}
}[document.documentElement.lang];
const $=i=>document.getElementById(i),esc=s=>s.replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const PR=['add-handbook','design-system-5.0','update-handbook'];
// merged: how many PRs are in main; moved: how many PRs already target main
function graph(merged,moved){
  const Y=220,R=[76,152,228],lv=i=>Y-52*(i+1),p=(d,c,x='')=>`<path d="${d}" fill="none" stroke="var(--${c})" stroke-width="7" stroke-linecap="round" stroke-linejoin="round" ${x}/>`;
  let s=p(`M14 ${Y}H436`,'ink');
  if(merged===3)PR.forEach((n,i)=>{const x=50+i*62,y=64+i*52;s+=`<path d="M${x} ${Y}V${y}" stroke="var(--merged)" stroke-width="2"/><circle cx="${x}" cy="${Y}" r="10" fill="var(--merged)" stroke="var(--bg)" stroke-width="3"/><text x="${x+10}" y="${y+5}">#${i+1} ${n}</text><text class="s" x="${x+10}" y="${y+23}">${S.inMain}</text>`});
  else{
    if(merged&&moved<=merged)s+=p(`M${R[merged-1]-52*merged} ${Y}L${R[merged-1]} ${lv(merged-1)}H246`,'line','stroke-dasharray="2 13"');
    for(let i=2;i>=merged;i--){const y=lv(i),main=i<moved,py=main?Y:lv(i-1);
      s+=p(`M${R[i]-(py-y)} ${py}L${R[i]} ${y}H246`,'open')+`<circle cx="246" cy="${y}" r="9" fill="var(--bg)" stroke="var(--open)" stroke-width="5"/><text x="264" y="${y+1}">#${i+1} ${PR[i]}</text><text class="s" x="264" y="${y+18}">→ ${main?'main':PR[i-1]}</text>`}
    for(let i=0;i<merged;i++)s+=`<circle cx="${290+i*62}" cy="${Y}" r="10" fill="var(--merged)" stroke="var(--bg)" stroke-width="3"/><text x="${290+i*62}" y="${Y+28}" text-anchor="middle">#${i+1}</text>`}
  const alt=`${S.merged}: ${merged}, ${S.open}: ${3-merged}`;
  return `<svg viewBox="10.5 36 439.5 220" role="img" aria-label="${alt}">${s}<text x="10.5" y="${Y+28}">main</text></svg>`}
$('done').innerHTML=Array.from({length:11},(_,i)=>`<li>#${i+3}</li>`).join('');

// First character of a line sets its colour: $ command, + green, ^ peach for an open PR, * mint for a merged one, ? question, ~ grey
const paint=t=>t.split('\n').map(l=>{const k={'$':'c','+':'g','^':'o','*':'m','?':'q','~':'d'}[l[0]];return k?`<span class="${k}">${esc(l.slice(1))}</span>`:esc(l)}).join('\n');
const T={
android:`$scripts/handbook/hb chain
main
^└─ #3 block-1-domain  Add the RouteReady domain layer
^   └─ #4 block-2-data  Add the lossless data pipeline
^      └─ #5 block-3-navigation  Add navigation and onboarding coordination
^         └─ #6 block-4-ui  Add the real onboarding screens and composition
^            └─ #7 block-5-maestro  Add the pinned Maestro smoke layer
^               └─ #8 block-6-coverage  Close the first Block 6 coverage gaps
^                  └─ #9 block-7-accessibility  Add accessibility and resilience coverage
^                     └─ #10 block-8-release  Add tag-gated release automation
^                        └─ #11 block-9-docs  Complete the documentation and release-readiness pass
^                           └─ #12 design-system-5.0  Move the app to design 5.0
^                              └─ #13 add-handbook  Connect the Mobile Team Handbook`,
stop:`~…
  gh pr edit 13 --repo … --base main

?Run it? [y/N]
Stopped: the command was not confirmed.
Merged: #3, #4, #5, #6, #7, #8, #9, #10, #11, #12.
Run this before anything else, otherwise the next PR would be merged into an old branch:
  gh pr edit 13 --repo … --base main`,
go:`$gh pr edit 13 --base main
$scripts/handbook/hb merge --up-to 13
…: #13 into main; #14 stay open.
+#13 is green.
~…
1/1  #13 Connect the Mobile Team Handbook

  gh pr merge 13 --repo … --merge --match-head-commit f90d744…

?Run it? [y/N] y
*#13 is merged.

Done: #13 merged into main. Check its CI:
~…`,
download:`$git switch -c add-handbook
$gh release download --repo dsprogramming/mobile-team-handbook --pattern handbook.py`,
dry:`$python3 handbook.py init --modules git,ci --dry-run
Connecting dsprogramming/swiftui-uikit-… to the handbook 0.6.0

+  + add    handbook.toml
+  + add    Scripts/handbook/README.md
+  + add    Scripts/handbook/ci/junit_failures.py
+  + add    Scripts/handbook/ci/runs.py
+  + add    Scripts/handbook/git/chain.py
+  + add    Scripts/handbook/handbook.py
+  + add    Scripts/handbook/handbook_config.py
+  + add    Scripts/handbook/hb
~…
Dry run: nothing was changed.`,
init:`$python3 handbook.py init --modules git,ci
~…
?Write these files? [y/N] y

handbook.py moved to Scripts/handbook/handbook.py

Done. Check the result with \`git status\` and send it as an ordinary pull request.
~…`,
doctor:`$Scripts/handbook/hb doctor
+  ok   handbook.toml is readable
+  ok   python3 is 3.9 or newer
+  ok   the installed files are in place
+  ok   gh is installed
+  ok   gh is signed in
+  ok   the repository dsprogramming/swiftui-uikit-… opens

The project is ready.`,
pr:`$git add handbook.toml Scripts/handbook
$git commit -m "Connect the project to the handbook scripts"
$git push -u origin add-handbook
$gh pr create --base main --fill`,
chain:`$Scripts/handbook/hb chain
main
^└─ #1 add-handbook  Connect the project to the handbook scripts
^   └─ #2 design-system-5.0  Apply design 5.0 with layouts for iPhone, …
^      └─ #3 update-handbook  Update the handbook to 0.5.0 and run CI …

Tip: update-handbook (#3). New work starts from it, and its PR targets it:
~…
Merge order, bottom first: #1 → #2 → #3`,
plan:`$Scripts/handbook/hb plan
Merge plan for dsprogramming/swiftui-uikit-…: 3 PR(s) into main. Nothing has been run.
~…
1. #1 Connect the project to the handbook scripts

  gh pr merge 1 --repo … --merge
  gh pr edit 2 --repo … --base main
  gh pr view 2 --repo … --json baseRefName,changedFiles,mergeable

2. #2 Apply design 5.0 with layouts for iPhone, iPhone Duo, and iPad

  gh pr merge 2 --repo … --merge
  gh pr edit 3 --repo … --base main
  gh pr view 3 --repo … --json baseRefName,changedFiles,mergeable

3. #3 Update the handbook to 0.5.0 and run CI on an older Mac

  gh pr merge 3 --repo … --merge
~…`};
for(const e of document.querySelectorAll('[data-term]')){
  const text=T[e.dataset.term],cmd=text.split('\n').filter(l=>l[0]==='$').map(l=>l.slice(1)).join('\n');
  e.innerHTML=`<div class="bar"><i></i><i></i><i></i><span>${esc(e.dataset.name)}</span>${cmd&&`<button data-copy="${esc(cmd)}">${S.copy}</button>`}</div><pre tabindex="0">${paint(text)}</pre>`}

// The replay of the merge: [merged, already targeting main, time on GitHub]
const ask='?Run it? [y/N] ';
const log=[
`$Scripts/handbook/hb merge
dsprogramming/swiftui-uikit-…: #1 → #2 → #3 into main.
+#3 is green.

1/3  #1 Connect the project to the handbook scripts

  gh pr merge 1 --repo … --merge --match-head-commit 67fb24f…
`,
`*#1 is merged.

  gh pr edit 2 --repo … --base main
`,
`+#2 now targets main.

2/3  #2 Apply design 5.0 with layouts for iPhone, iPhone Duo, and iPad

  gh pr merge 2 --repo … --merge --match-head-commit 81faf33…
`,
`*#2 is merged.

  gh pr edit 3 --repo … --base main
`,
`+#3 now targets main.

3/3  #3 Update the handbook to 0.5.0 and run CI on an older Mac

  gh pr merge 3 --repo … --merge --match-head-commit 1fef42a…
`,
`*#3 is merged.

Done: #1, #2, #3 merged into main. Check its CI:
~…`];
const st=[[0,1,''],[1,1,'23:53:51'],[1,2,'23:53:57'],[2,2,'23:54:04'],[2,3,'23:54:10'],[3,3,'23:54:16']];
let k=0;
const show=()=>{const [m,t,h]=st[k];$('live').innerHTML=graph(m,t);$('cap').textContent=S.caps[k];$('time').textContent=h&&S.time+h;
  $('log').innerHTML=log.slice(0,k+1).map((x,i)=>paint(x+(i<5?'\n'+ask+(i<k?'y':'')+'\n':''))).join('');$('log').scrollTop=1e6;
  $('yes').disabled=k===5;$('back').disabled=$('reset').disabled=k===0};
$('yes').onclick=()=>{if(k<5)k++;show()};$('back').onclick=()=>{if(k)k--;show()};$('reset').onclick=()=>{k=0;show()};show();
document.addEventListener('click',async e=>{const b=e.target.closest('[data-copy]');if(!b)return;try{await navigator.clipboard.writeText(b.dataset.copy);b.textContent=S.copied}catch{b.textContent=S.failed}setTimeout(()=>b.textContent=S.copy,1600)});
}
