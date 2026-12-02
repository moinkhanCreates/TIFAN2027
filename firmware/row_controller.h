// C++ port of weeder/control.py RowController. No heap, no Arduino dependency.
// NOT tested on a microcontroller. double is software-emulated on many MCUs: check loop time.
#pragma once
#include <stdint.h>

struct Params {
  double guard=50, margin=15, t_in=70, t_out=70, dwell=5, v_min=100, v_max=750,
         frame_to=300, hb_to=100, cam_near=250, cam_far=550, merge=60, min_conf=0.35;
};
enum State { STANDBY, WORKING, FAULT };

class RowController {
 public:
  explicit RowController(const Params& p = Params()) : c(p) {}
  State state = STANDBY;
  void heartbeat(double now) { last_hb = now; has_hb = true; }

  // Call frameBegin, addStem for each detection (VALID frames only), then frameEnd.
  void frameBegin() {}
  void addStem(double odo_cap, double ahead, double conf) {
    if (conf >= c.min_conf) { add(odo_cap + ahead); }
  }
  void frameEnd(double now, double odo_cap, bool valid) {
    if (!valid) { has_cov = false; return; }
    last_frame = now; has_frame = true;
    double a = odo_cap + c.cam_near, b = odo_cap + c.cam_far;
    if (!has_cov || a > cov_b) { cov_a = a; cov_b = b; has_cov = true; }
    else if (b > cov_b) cov_b = b;
  }
  void resetFault() {
    if (state != FAULT) return;
    state = STANDBY; has_hb = has_frame = has_cov = false; n = 0; overflow = false; extend = false;
  }
  bool update(double now, double odo, double v, bool armed, bool hitch, bool estop, bool enc_ok) {
    if (state == FAULT) return false;
    if (estop || !enc_ok || overflow) return stop(FAULT);
    if (v < 0 || !armed || !hitch) { n = 0; has_cov = false; return stop(STANDBY); }
    if (has_hb && now - last_hb > c.hb_to) return stop(FAULT);
    if (!has_hb || v < c.v_min || v > c.v_max) return stop(STANDBY);
    state = WORKING;
    if (!has_frame || now - last_frame > c.frame_to) { has_cov = false; return stop(WORKING); }
    double pad = c.guard + c.margin;
    prune(odo - pad - 100);
    double t = extend ? c.t_out : c.t_in + c.t_out + c.dwell;
    double end = odo + v * t / 1000;
    if (!(has_cov && cov_a <= odo && cov_b >= end + pad)) return stop(WORKING);
    for (int i = 0; i < n; i++)
      if (lo[i] - pad <= end && hi[i] + pad >= odo) return stop(WORKING);
    return extend = true;
  }

 private:
  static const int MAX = 32;
  Params c;
  double lo[MAX], hi[MAX], last_hb = 0, last_frame = 0, cov_a = 0, cov_b = 0;
  int n = 0;
  bool has_hb = false, has_frame = false, has_cov = false, extend = false, overflow = false;

  bool stop(State s) { state = s; extend = false; return false; }
  void add(double s) {
    double a = s, b = s; int k = 0;
    for (int i = 0; i < n; i++) {
      if (s >= lo[i] - c.merge && s <= hi[i] + c.merge) {
        if (lo[i] < a) a = lo[i];
        if (hi[i] > b) b = hi[i];
      } else { lo[k] = lo[i]; hi[k] = hi[i]; k++; }
    }
    n = k;
    if (n >= MAX) { overflow = true; return; }   // never silently drop a crop
    lo[n] = a; hi[n] = b; n++;
  }
  void prune(double behind) {
    int k = 0;
    for (int i = 0; i < n; i++) if (hi[i] >= behind) { lo[k] = lo[i]; hi[k] = hi[i]; k++; }
    n = k;
  }
};
