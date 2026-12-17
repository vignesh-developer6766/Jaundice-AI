import assert from 'node:assert/strict';
import test from 'node:test';
import {
  validatePatientForm,
  validateSingleField,
} from '../src/utils/validation.ts';
import type { PatientFormValues } from '../src/types/assessment.ts';

const VALID_VALUES: PatientFormValues = {
  age: '52',
  gender: 'Male',
  total_bilirubin: '3.4',
  direct_bilirubin: '1.6',
  alkaline_phosphotase: '280',
  sgpt: '78',
  sgot: '92',
  total_proteins: '6.2',
  albumin: '2.9',
  ag_ratio: '0.88',
};

test('validatePatientForm accepts all 10 valid ILPD inputs and produces exact payload keys', () => {
  const { errors, payload } = validatePatientForm(VALID_VALUES);
  assert.deepEqual(errors, {});
  assert.deepEqual(payload, {
    age: 52,
    gender: 'Male',
    total_bilirubin: 3.4,
    direct_bilirubin: 1.6,
    alkaline_phosphotase: 280,
    sgpt: 78,
    sgot: 92,
    total_proteins: 6.2,
    albumin: 2.9,
    ag_ratio: 0.88,
  });
});

test('validatePatientForm rejects empty required fields', () => {
  const emptyValues: PatientFormValues = {
    age: '',
    gender: '',
    total_bilirubin: '',
    direct_bilirubin: '',
    alkaline_phosphotase: '',
    sgpt: '',
    sgot: '',
    total_proteins: '',
    albumin: '',
    ag_ratio: '',
  };

  const { errors, payload } = validatePatientForm(emptyValues);
  assert.equal(payload, null);
  assert.equal(Object.keys(errors).length, 10);
});

test('validateSingleField enforces age integer range 1..120', () => {
  assert.ok(validateSingleField('age', '0'));
  assert.ok(validateSingleField('age', '121'));
  assert.ok(validateSingleField('age', '-3'));
  assert.ok(validateSingleField('age', '45.5'));
  assert.ok(validateSingleField('age', 'abc'));
  assert.equal(validateSingleField('age', '1'), undefined);
  assert.equal(validateSingleField('age', '120'), undefined);
});

test('validateSingleField enforces Male/Female gender only', () => {
  assert.ok(validateSingleField('gender', ''));
  assert.ok(validateSingleField('gender', 'Other'));
  assert.equal(validateSingleField('gender', 'Male'), undefined);
  assert.equal(validateSingleField('gender', 'Female'), undefined);
});

test('validateSingleField rejects negative, non-numeric, and Infinity lab values', () => {
  const labFields = [
    'total_bilirubin',
    'direct_bilirubin',
    'alkaline_phosphotase',
    'sgpt',
    'sgot',
    'total_proteins',
    'albumin',
    'ag_ratio',
  ] as const;

  for (const field of labFields) {
    assert.ok(validateSingleField(field, '-0.1'), `${field} should reject negative`);
    assert.ok(validateSingleField(field, 'not-a-number'), `${field} should reject text`);
    assert.ok(validateSingleField(field, 'Infinity'), `${field} should reject Infinity`);
    assert.ok(validateSingleField(field, 'NaN'), `${field} should reject NaN`);
    assert.equal(validateSingleField(field, '0'), undefined, `${field} allows 0`);
    assert.equal(validateSingleField(field, '1.5'), undefined, `${field} allows positive float`);
  }
});
