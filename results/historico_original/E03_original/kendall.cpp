#include <algorithm>
#include <cstdint>
#include <cmath>
#include <numeric>
#include <utility>
#include <vector>

static long long tied_pairs_sorted(std::vector<double>& x) {
    std::sort(x.begin(), x.end());
    long long total = 0;
    for (std::size_t i = 0, j; i < x.size(); i = j) {
        for (j = i + 1; j < x.size() && x[j] == x[i]; ++j) {}
        long long c = static_cast<long long>(j - i);
        total += c * (c - 1) / 2;
    }
    return total;
}

extern "C" void e03_kendall(const double* x, const double* y, long long n, long long* out) {
    std::vector<long long> order(n);
    std::iota(order.begin(), order.end(), 0);
    std::stable_sort(order.begin(), order.end(), [&](long long i, long long j) { return x[i] < x[j]; });

    std::vector<double> sorted_y(y, y + n);
    std::sort(sorted_y.begin(), sorted_y.end());
    sorted_y.erase(std::unique(sorted_y.begin(), sorted_y.end()), sorted_y.end());
    std::vector<long long> yr(n);
    for (long long i = 0; i < n; ++i)
        yr[i] = std::lower_bound(sorted_y.begin(), sorted_y.end(), y[i]) - sorted_y.begin() + 1;
    std::vector<long long> tree(sorted_y.size() + 1, 0);
    auto prefix = [&](long long i) {
        long long s = 0;
        for (; i > 0; i -= i & -i) s += tree[i];
        return s;
    };
    auto add = [&](long long i) {
        for (; i < static_cast<long long>(tree.size()); i += i & -i) tree[i]++;
    };

    long long discordant = 0, comparable = 0, inserted = 0;
    for (long long i = 0; i < n;) {
        long long j = i + 1;
        while (j < n && x[order[j]] == x[order[i]]) ++j;
        for (long long k = i; k < j; ++k) {
            long long r = yr[order[k]], le = prefix(r), lt = prefix(r - 1);
            discordant += inserted - le;
            comparable += lt + inserted - le;
        }
        for (long long k = i; k < j; ++k) { add(yr[order[k]]); ++inserted; }
        i = j;
    }

    std::vector<double> xs(x, x + n), ys(y, y + n);
    long long tx = tied_pairs_sorted(xs), ty = tied_pairs_sorted(ys);
    std::vector<std::pair<double, double>> joint(n);
    for (long long i = 0; i < n; ++i) joint[i] = {x[i], y[i]};
    std::sort(joint.begin(), joint.end());
    long long tb = 0;
    for (long long i = 0, j; i < n; i = j) {
        for (j = i + 1; j < n && joint[j] == joint[i]; ++j) {}
        long long c = j - i;
        tb += c * (c - 1) / 2;
    }
    out[0] = discordant;
    out[1] = comparable;
    out[2] = tx;
    out[3] = ty;
    out[4] = tb;
}
