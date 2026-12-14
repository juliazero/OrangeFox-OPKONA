class ScopedCpuRenderAffinity {
    cpu_set_t original{};
    bool changed = false;

    // Kona has a 4+3+1 topology. Only opt in after both faster policies
    // are positively identified. Never constrain I/O or event workers.
    static bool hasBigCluster() {
        FILE* f = fopen("/sys/devices/system/cpu/cpufreq/policy4/related_cpus", "r");
        if (!f) return false;
        int a, b, c, extra;
        int n = fscanf(f, "%d %d %d %d", &a, &b, &c, &extra);
        fclose(f);
        if (n != 3 || a != 4 || b != 5 || c != 6) return false;
        f = fopen("/sys/devices/system/cpu/cpufreq/policy7/related_cpus", "r");
        if (!f) return false;
        n = fscanf(f, "%d %d", &a, &extra);
        fclose(f);
        return n == 1 && a == 7;
    }

public:
    ScopedCpuRenderAffinity() {
        static const bool supported = hasBigCluster();
        if (!supported || DataManager::GetIntValue("tw_busy") != 0) return;
        if (sched_getaffinity(0, sizeof(original), &original)) return;
        cpu_set_t preferred;
        CPU_ZERO(&preferred);
        for (int i = 4; i <= 7; ++i)
            if (CPU_ISSET(i, &original)) CPU_SET(i, &preferred);
        if (!CPU_COUNT(&preferred) || CPU_EQUAL(&original, &preferred)) return;
        changed = sched_setaffinity(0, sizeof(preferred), &preferred) == 0;
    }
    ~ScopedCpuRenderAffinity() {
        if (changed) sched_setaffinity(0, sizeof(original), &original);
    }
};
