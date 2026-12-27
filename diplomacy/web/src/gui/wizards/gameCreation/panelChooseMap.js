// ==============================================================================
// Copyright (C) 2019 - Philip Paquette, Steven Bocco
//
//  This program is free software: you can redistribute it and/or modify it under
//  the terms of the GNU Affero General Public License as published by the Free
//  Software Foundation, either version 3 of the License, or (at your option) any
//  later version.
//
//  This program is distributed in the hope that it will be useful, but WITHOUT
//  ANY WARRANTY; without even the implied warranty of MERCHANTABILITY or FITNESS
//  FOR A PARTICULAR PURPOSE.  See the GNU Affero General Public License for more
//  details.
//
//  You should have received a copy of the GNU Affero General Public License along
//  with this program.  If not, see <https://www.gnu.org/licenses/>.
// ==============================================================================
import React from "react";
import {Maps} from "./mapList";
import {FancyBox} from "../../components/fancyBox";
import PropTypes from "prop-types";
import standardMap from "../../../diplomacy/maps/svg/standard.svg";
import ancmedMap from "../../../diplomacy/maps/svg/ancmed.svg";
import modernMap from "../../../diplomacy/maps/svg/modern.svg";
import pureMap from "../../../diplomacy/maps/svg/pure.svg";

const MAP_IMAGES = {standard: standardMap, ancmed: ancmedMap, modern: modernMap, pure: pureMap};

export class PanelChooseMap extends React.Component {
    render() {
        const selected = this.props.params.map;
        const entries = Maps.flatMap(map => map.variants || [map])
            .filter(map => this.props.availableMaps[map.name]);
        const descriptions = {
            standard: 'Seven powers compete for Europe in 1901.',
            standard_advisor: 'Classic Europe with the Advisor portrait and a fleet in Rome.',
            standard_fleet_rome: 'Classic rules with an Italian fleet in Rome.',
            ancmed: 'Rome, Carthage, Greece, Egypt and Persia · 34 supply centers · Spring 1.',
            ancmed_age_of_empires: 'Five ancient powers with alternative starting conditions.',
            modern: 'Ten powers compete in Europe in 1994.',
            pure: 'A compact seven-power strategic contest.'
        };
        const active = entries.find(map => map.name === selected.name);
        return (
            <FancyBox title={'Statecraft · Choose a campaign'} onClose={this.props.cancel}>
                <div className="statecraft-map-picker">
                    <div className="statecraft-map-options">
                        {entries.map(map => (
                            <button key={map.name} type="button"
                                className={'statecraft-map-option' + (active === map ? ' selected' : '')}
                                aria-pressed={active === map}
                                onClick={() => this.props.onUpdateParams({map})}>
                                <strong>{map.map && map.name !== 'standard' && map.name !== 'standard_advisor' ? map.map.title + ' · ' : ''}{map.title}</strong>
                                <small>{descriptions[map.name] || 'Alternative starting conditions'}</small>
                                <small>{this.props.availableMaps[map.name].powers.length} powers</small>
                            </button>
                        ))}
                    </div>
                    <div className="statecraft-map-preview">
                        {active && <img className="img-fluid" src={MAP_IMAGES[active.svgName()]} alt={active.title}/>}
                        <button type="button" className="btn btn-primary btn-block mt-2"
                            disabled={!active} onClick={() => this.props.forward()}>Continue →</button>
                    </div>
                </div>
            </FancyBox>
        );
    }
}

PanelChooseMap.propTypes = {
    forward: PropTypes.func.isRequired,
    cancel: PropTypes.func.isRequired,
    params: PropTypes.object.isRequired,
    onUpdateParams: PropTypes.func.isRequired
};
