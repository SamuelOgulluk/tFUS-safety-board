function report = simulation_run(shot, reflection_order)
% Shared setup. reflection_order 0 is the fast march, 2 adds one round trip.
    if nargin < 1 || isempty(shot)
        shot = [];
    end
    if nargin < 2
        reflection_order = 0;
    end
    here = fileparts(mfilename("fullpath"));
    gui = fileparts(fileparts(here));
    addpath(here);
    addpath(fullfile(gui, "vendor", "tFUS_neuronavigation", "mSOUNDv03"));
    addpath(fullfile(gui, "vendor", "tFUS_neuronavigation", "Library"));
    if reflection_order > 0
        out = fullfile(gui, "reports", "simulation_detailed");
        solver_name = "mSOUND correction, reflection order " + reflection_order + ", three reference speeds";
    else
        out = fullfile(gui, "reports", "simulation_safety");
        solver_name = "mSOUND correction, no reflection";
    end
    if ~isfolder(out)
        mkdir(out);
    end

    data = simulation_data();
    shot = simulation_shot(shot, data);
    grid = simulation_grid(shot, data);
    source = simulation_source(grid.mgrid, grid.sagitta, grid.focus, grid.radius, data, grid.freq);
    [head, pose] = simulation_head(gui, shot, grid.geometric_mm * 1e-3, data);
    [medium, poro_grid, water] = simulation_medium(grid.mgrid, head, pose, data);

    lo = min(medium.c(:));
    hi = max(medium.c(:));
    if hi - lo < 1
        hi = lo + 1;
    end
    if reflection_order > 0
        c_ref = [data.water.c, data.brain.c, data.bone.c];
    else
        c_ref = [lo, hi];
    end
    omega = 2 * pi * grid.freq;
    fprintf("mSOUND on %s, %d x %d x %d, path %.0f mm, reflections %d\n", pose.target_name, grid.mgrid.num_x, grid.mgrid.num_y, grid.mgrid.num_z, pose.depth_mm, reflection_order);
    P_skull = Forward3D_fund(grid.mgrid, medium, source, omega, reflection_order, c_ref, 'correction', 'NRL');
    P_water = Forward3D_fund(grid.mgrid, water, source, omega, 0, [data.water.c, data.water.c], 'layer', 'NRL');

    report = simulation_metrics(shot, grid, pose, medium, poro_grid, P_skull, P_water, data, solver_name);
    simulation_figures(out, grid.mgrid, medium, poro_grid, head, pose, report);
    report = rmfield(report, ["p_abs", "p_water_abs"]);
    save(fullfile(out, "simulation_safety.mat"), "report", "-v7.3");
end
