/* eslint-env jest */
import React from 'react';
import {renderToStaticMarkup} from 'react-dom/server';
import {phaseLabel} from './board_header';
import {OrderTargets} from './order_targets';

test.each([['S1901M', 'Spring 1901 · Movement'], ['F1903R', 'Fall 1903 · Retreats'],
    ['W1905A', 'Winter 1905 · Adjustments'], ['COMPLETED', 'COMPLETED']])(
    'formats board phase %s', (phase, label) => expect(phaseLabel(phase)).toBe(label));

test('markers follow the selected unit and engine choices', () => {
    const tree = {M: {'A PAR': ['BUR', 'PIC']}};
    const markers = path => renderToStaticMarkup(<OrderTargets type="M" path={path} tree={tree}/>);
    expect(markers([])).toBe('');
    expect(markers(['A PAR']).match(/<circle/g)).toHaveLength(3);
});
