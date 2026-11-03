function shot = simulation_shot(shot, data)
% Fill any missing shot field from simulation_data.
    if nargin < 1 || isempty(shot)
        shot = struct();
    end
    base = data.shot;
    names = fieldnames(base);
    for index = 1:numel(names)
        if ~isfield(shot, names{index}) || isempty(shot.(names{index}))
            shot.(names{index}) = base.(names{index});
        end
    end
end
