function report = simulation_detailed(shot)
% Heavy check: 3D k-Wave, full wave, with loss and nonlinearity.
    if nargin < 1
        shot = [];
    end
    report = simulation_kwave(shot);
end
