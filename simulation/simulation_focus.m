function span_mm = simulation_focus(coord_mm, values, index)
% Length of the region that stays above half the peak amplitude.
    level = values(index) / 2;
    left = index;
    while left > 1 && values(left - 1) >= level
        left = left - 1;
    end
    right = index;
    count = numel(values);
    while right < count && values(right + 1) >= level
        right = right + 1;
    end
    span_mm = abs(coord_mm(right) - coord_mm(left));
end
