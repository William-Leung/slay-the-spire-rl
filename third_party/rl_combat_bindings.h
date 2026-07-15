#pragma once

namespace pybind11 {
class module_;
}

namespace sts_rl {
void bind_combat(pybind11::module_ &m);
}
