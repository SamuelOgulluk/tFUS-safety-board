function grid = simulation_grid(shot, data)
% Transducer grid: odd lateral size, about lambda/5.
    grid.freq = shot.f_mhz * 1e6;
    grid.focus = shot.focus_mm * 1e-3;
    grid.radius = shot.aperture_mm * 1e-3 / 2;
    grid.sagitta = grid.focus - sqrt(grid.focus ^ 2 - grid.radius ^ 2);
    grid.geometric_mm = sqrt(grid.focus ^ 2 - grid.radius ^ 2) * 1e3;
    lambda = data.water.c / grid.freq;
    dx = lambda / data.points_per_lambda;
    width = 2 * grid.radius * 1.45;
    nx = ceil(width / dx);
    if mod(nx, 2) == 0
        nx = nx + 1;
    end
    dx = width / nx;
    depth = grid.geometric_mm * 1e-3 + 0.03;
    nz = round(depth / dx) + 1;
    z_length = (nz - 1) * dx;
    grid.dx = dx;
    grid.mgrid = set_grid(0, 0, dx, nx * dx, dx, nx * dx, dx, z_length);
end
