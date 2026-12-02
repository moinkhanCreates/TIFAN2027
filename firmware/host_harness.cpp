#include <cstdio>
#include "row_controller.h"
int main() {
  RowController r; char k;
  while (scanf(" %c", &k) == 1) {
    if (k == 'H') { double t; if (scanf("%lf", &t) != 1) break; r.heartbeat(t); }
    else if (k == 'V') {
      double t, o; int valid, m; if (scanf("%lf %lf %d %d", &t, &o, &valid, &m) != 4) break;
      r.frameBegin();
      for (int i = 0; i < m; i++) { double d, c; if (scanf("%lf %lf", &d, &c) != 2) return 1; if (valid) r.addStem(o, d, c); }
      r.frameEnd(t, o, valid);
    } else if (k == 'R') r.resetFault();
    else if (k == 'U') {
      double t, o, v; int a, h, e, n; if (scanf("%lf %lf %lf %d %d %d %d", &t, &o, &v, &a, &h, &e, &n) != 7) break;
      bool x = r.update(t, o, v, a, h, e, n); printf("%d %d\n", (int)x, (int)r.state);
    }
  }
}
