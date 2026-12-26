import assert from 'node:assert/strict'
import { test } from 'node:test'
import { check, describeDriver, FIELDS, partsAtFault, percent, place, RISKY, SAFE, spindlePower, splitCitations, tidy, TYPICAL } from './readings.js'

const field = (name) => FIELDS.find((f) => f.name === name)

test('limits match the API', () => {
  assert.ok(check(field('air_temperature'), '250').error)
  assert.ok(check(field('air_temperature'), '350').error)
  assert.ok(!check(field('torque'), '0').error)
  assert.ok(check(field('torque'), '-1').error)
  assert.ok(check(field('rotational_speed'), '0').error)
})

test('text and blanks are errors, unusual values are warnings', () => {
  for (const text of ['', ' ', 'abc']) assert.ok(check(field('torque'), text).error)
  assert.ok(check(field('torque'), '120').warning)
})

test('examples are valid and inside the training data', () => {
  for (const example of [RISKY, SAFE, TYPICAL]) for (const f of FIELDS) assert.deepEqual(check(f, example[f.name]), {})
})

test('never claims certainty', () => {
  assert.equal(percent(1), 'over 99.9%')
  assert.equal(percent(0), 'under 0.1%')
  assert.equal(percent(0.453), '45.3%')
})

test('drivers have plain names', () => {
  assert.deepEqual(describeDriver({ feature: 'strain', value: 14950 }), { label: 'Tool strain', reading: '14,950 min·Nm' })
  assert.equal(describeDriver({ feature: 'torque', value: 12, side: 'low' }).reading, '12 Nm, on the low side')
  assert.equal(describeDriver({ feature: 'type', value: 0, side: null }).reading, 'Low')
})

test('only real sources become links', () => {
  assert.deepEqual(splitCitations('Check it [1], not [9].', 3), ['Check it ', 1, ', not ', '[9]', '.'])
})

test('cut passages are marked as cut', () => {
  assert.equal(tidy('iven below. Keep cutters sharp.'), '… below. Keep cutters sharp.')
})

test('slider positions stay on the track', () => {
  assert.equal(place(field('tool_wear'), 0), 0)
  assert.equal(place(field('tool_wear'), 400), 100)
})

test('spindle power matches the model feature', () => {
  assert.equal(spindlePower({ torque: '40', rotational_speed: '1500' }).toFixed(2), '6.28')
})

test('parts light up only when a failure is expected', () => {
  const drivers = [{ feature: 'strain' }, { feature: 'temp_diff' }]
  assert.deepEqual([...partsAtFault({ failure_expected: true, drivers })], ['cutter', 'chuck', 'air', 'work'])
  assert.equal(partsAtFault({ failure_expected: false, drivers }).size, 0)
  assert.equal(partsAtFault(undefined).size, 0)
})
