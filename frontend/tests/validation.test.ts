import assert from 'node:assert/strict';
import test from 'node:test';
import { ILPD_FEATURES } from '../src/constants/ilpd.ts';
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


test('all 10 ILPD features map distinctly without shifting SGOT, TP, ALB, or A/G Ratio', () => {
  const userCaseValues: PatientFormValues = {
    age: '45',
    gender: 'Male',
    total_bilirubin: '1.2',
    direct_bilirubin: '0.3',
    alkaline_phosphotase: '180',
    sgpt: '35',
    sgot: '40',
    total_proteins: '6.8',
    albumin: '3.5',
    ag_ratio: '1.0',
  };

  const { errors, payload } = validatePatientForm(userCaseValues);
  assert.deepEqual(errors, {});
  assert.ok(payload);

  const expectedByColumn: Record<string, number | string> = {
    Age: 45,
    Gender: 'Male',
    TB: 1.2,
    DB: 0.3,
    Alkphos: 180,
    Sgpt: 35,
    Sgot: 40,
    TP: 6.8,
    ALB: 3.5,
    'A/G Ratio': 1.0,
  };

  assert.equal(ILPD_FEATURES.length, 10);
  for (const feature of ILPD_FEATURES) {
    assert.equal(
      payload[feature.formKey],
      expectedByColumn[feature.datasetColumn],
      `Mismatch for ${feature.datasetColumn} (${feature.formKey})`
    );
  }
});
