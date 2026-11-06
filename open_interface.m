function app = open_interface
% Adds the matlab folder and opens the operator window.
    root = fileparts(mfilename("fullpath"));
    addpath(fullfile(root, "matlab"));
    if nargout == 0
        tfus_operator;
    else
        app = tfus_operator();
    end
end

