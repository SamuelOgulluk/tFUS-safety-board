function report = simulation_safety(shot)
% Fast march: one-way linear field, no reflected wave.
    if nargin < 1
        shot = [];
    end
    report = simulation_run(shot, 0);
end
