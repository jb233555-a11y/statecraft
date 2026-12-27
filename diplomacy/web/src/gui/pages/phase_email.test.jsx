/* eslint-env jest */
import React from "react";
import ReactDOM from "react-dom";
import {act} from "react-dom/test-utils";
import PhaseEmail from "./phase_email";

test("players can verify and then disable email alerts", async () => {
    const root = document.createElement("div");
    const original = global.fetch;
    const results = [{available: true, active: false}, {sent: true}, {active: true}, {active: false}];
    global.fetch = jest.fn(async () => ({ok: true, json: async () => results.shift()}));
    try {
        await act(async () => { ReactDOM.render(<PhaseEmail token="test"/>, root); });
        async function submit(value) {
            if (value) root.querySelector('input').value = value;
            await act(async () => {
                root.querySelector('form').dispatchEvent(new Event('submit', {bubbles: true, cancelable: true}));
            });
        }
        await submit('alice@example.org');
        expect(root.textContent).toContain("Check your inbox");
        await submit('012345');
        expect(root.textContent).toContain("Turn off");
        await submit();
        expect(root.textContent).toContain("turned off");
        expect(global.fetch.mock.calls.map(([, options]) => JSON.parse(options.body))).toEqual([
            {action: 'status'}, {action: 'request', email: 'alice@example.org'},
            {action: 'verify', code: '012345'}, {action: 'disable'}
        ]);
    } finally {
        ReactDOM.unmountComponentAtNode(root);
        global.fetch = original;
    }
});
