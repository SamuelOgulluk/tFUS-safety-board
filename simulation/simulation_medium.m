function [medium, poro_grid, water] = simulation_medium(mgrid, head, pose, data)
% Skull medium on the beam grid, plus the same grid filled with water.
    [medium, poro_grid] = skull_medium(mgrid, head, pose, data);
    water = water_medium(mgrid, data);
end

function [medium, poro_grid] = skull_medium(mgrid, head, pose, data)
    [xb, yb, zb] = ndgrid(mgrid.x, mgrid.y, mgrid.z);
    world = pose.center.' + [xb(:), yb(:), zb(:)] * pose.R;
    por = head.Fporo(world(:, 1), world(:, 2), world(:, 3));
    mask = head.Fmask(world(:, 1), world(:, 2), world(:, 3));
    por(isnan(por)) = 1;
    mask(isnan(mask)) = 0;
    poro_grid = reshape(por, size(xb));
    mask = reshape(mask, size(xb));
    tissue = mask > 0.5;
    c = data.water.c * ones(size(poro_grid));
    rho = data.water.rho * ones(size(poro_grid));
    alpha = data.water.alpha * ones(size(poro_grid));
    c(tissue) = data.brain.c * poro_grid(tissue) + data.bone.c * (1 - poro_grid(tissue));
    rho(tissue) = data.brain.rho * poro_grid(tissue) + data.bone.rho * (1 - poro_grid(tissue));
    alpha(tissue) = data.brain.alpha * poro_grid(tissue) + data.bone.alpha * (1 - poro_grid(tissue));
    medium = blank_medium(c, rho, alpha, data);
end

function medium = water_medium(mgrid, data)
    shape = [mgrid.num_x, mgrid.num_y, mgrid.num_z];
    c = data.water.c * ones(shape);
    rho = data.water.rho * ones(shape);
    alpha = data.water.alpha * ones(shape);
    medium = blank_medium(c, rho, alpha, data);
end

function medium = blank_medium(c, rho, alpha, data)
    medium.c0 = data.brain.c;
    medium.rho0 = data.brain.rho;
    medium.beta0 = data.beta;
    medium.ca0 = data.brain.alpha;
    medium.cb0 = data.alpha_power;
    medium.c = c;
    medium.rho = rho;
    medium.beta = zeros(size(c));
    medium.ca = alpha;
    medium.cb = data.alpha_power * ones(size(c));
    medium.NRL_gamma = data.nrl_gamma;
    medium.NRL_alpha = data.nrl_alpha;
end
