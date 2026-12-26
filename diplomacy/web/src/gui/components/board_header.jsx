import React from 'react';
import PropTypes from 'prop-types';

export function phaseLabel(phase) {
    const season = {S: 'Spring', F: 'Fall', W: 'Winter'}[phase[0]];
    const step = {M: 'Movement', R: 'Retreats', A: 'Adjustments'}[phase[5]];
    return season && step ? `${season} ${phase.slice(1, 5)} · ${step}` : phase;
}

export function BoardHeader({game, details}) {
    return (
        <section className="board-header">
            <details>
                <summary>
                    {phaseLabel(game.phase)}
                    <span className="board-status">{game.status}</span>
                    {game.deadline > 0 && <span> · {game.deadline_timer ?? game.deadline}s</span>}
                </summary>
                <div className="board-details">{details}{game.note && <p>{game.note}</p>}</div>
            </details>
            <div className="center-counts" aria-label="Supply centers by power">
                {Object.keys(game.powers).sort().map(name => (
                    <span key={name} title={name + ' supply centers'} className={name.toLowerCase()}>
                        {name.slice(0, 3)} <b>{game.powers[name].centers.length}</b>
                    </span>
                ))}
            </div>
        </section>
    );
}

BoardHeader.propTypes = {game: PropTypes.object.isRequired, details: PropTypes.string.isRequired};
