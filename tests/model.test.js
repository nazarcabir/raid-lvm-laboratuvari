const assert = require("node:assert/strict");
const {raid, lvm, recoverStripe, snapshot} = require("../static/lab.js");

for (const [level, count, size, readable] of [[0,2,256,false],[1,2,128,true],[5,3,256,true],[10,4,256,true]]) {
  assert.equal(raid(level, false).count, count);
  assert.equal(raid(level, false).capacity, size);
  assert.equal(raid(level, false).accessible, true);
  assert.equal(raid(level, true).accessible, readable);
}
assert.deepEqual(raid(0, false).rows.flat(), ["A","B","C","D","E","F"]);
assert.ok(raid(1, false).rows.every(row => row[0] === row[1]));
assert.ok(raid(10, false).rows.every(([a,b,c,d]) => a === b && c === d && a !== c));
assert.deepEqual(snapshot(true, true), {origin:"B",copy:"A",copiesBeforeWrite:1});
assert.deepEqual(snapshot(false, true), {origin:"B",copy:null,copiesBeforeWrite:0});
assert.deepEqual(raid(5, false).rows.map(row => row.findIndex(block => block.startsWith("P"))), [2,1,0]);
assert.deepEqual(lvm(false), {before:64,current:64,free:192});
assert.deepEqual(lvm(true), {before:64,current:128,free:128});
const parityRows = raid(5, true).rows;
assert.deepEqual(recoverStripe(parityRows[0], 0), {block:"A",parity:6,survivingData:3,recovered:5});
assert.equal(recoverStripe(parityRows[0], 1).recovered, 3);
assert.equal(recoverStripe(parityRows[1], 2).recovered, 6);
assert.equal(recoverStripe(parityRows[2], 0), null);
console.log("RAID kapasite, yerleşim, arıza ve LVM model kontrolleri geçti.");

