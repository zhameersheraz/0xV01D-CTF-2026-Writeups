const spool=[17,34,48,32,18,64,35,16,49,33,18,32];
const slip=[3,1,4,2,2,4,1,3,1,2,3,4];

function printTray(input){
  const tray=input.slice();
  function cycle(ids){let v=tray[ids.at(-1)];for(let j=ids.length-1;j>0;j--)tray[ids[j]]=tray[ids[j-1]];tray[ids[0]]=v}
  for(const instruction of spool){
    const p=instruction%16,i=4*p;
    switch(Math.floor(instruction/16)){
      case 1:cycle([i,i+1,i+2,i+3]);break;
      case 2:cycle([p,p+4,p+8]);break;
      case 3:cycle([i,i+3]);cycle([i+1,i+2]);break;
      case 4:for(let k=0;k<4;k++)cycle([k,8+k]);break;
    }
  }
  return tray;
}

const src = printTray([...Array(12).keys()]);
const input = new Array(12);
for (let pos = 0; pos < 12; pos++) input[src[pos]] = slip[pos];
const out = printTray(input);
console.log('permutation :', JSON.stringify(src));
console.log('input order :', JSON.stringify(input));
console.log('cones       :', [0,1,2].map(c => input.slice(c*4, c*4+4).join(' ')).join('  '));
console.log('printTray   :', JSON.stringify(out), ' == slip ', JSON.stringify(out) === JSON.stringify(slip));
console.log('FLAG: 0xV01D{LAST_ORDER_' + input.join('') + '}');
