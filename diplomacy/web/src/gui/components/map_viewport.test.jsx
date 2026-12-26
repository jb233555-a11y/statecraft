/* eslint-env jest */
import React from 'react';
import ReactDOM from 'react-dom';
import {MapViewport} from './map_viewport';

test('map can zoom to 400%, zoom out and fit without losing the game board', () => {
    const root = document.createElement('div');
    document.body.appendChild(root);
    ReactDOM.render(<MapViewport id="current-map"><svg/></MapViewport>, root);
    const map = root.querySelector('#current-map');
    const [fit, minus, plus] = root.querySelectorAll('button');
    expect(fit.disabled).toBe(true);
    for (let i = 0; i < 6; ++i) plus.click();
    expect(plus.disabled).toBe(true);
    expect(map.style.getPropertyValue('--map-width')).toBe('400%');
    minus.click();
    expect(map.style.getPropertyValue('--map-width')).toBe('350%');
    fit.click();
    expect(minus.disabled).toBe(true);
    expect(map.style.getPropertyValue('--map-width')).toBe('100%');
    expect(root.querySelector('#current-map')).toBe(map);
    ReactDOM.unmountComponentAtNode(root);
    root.remove();
});
