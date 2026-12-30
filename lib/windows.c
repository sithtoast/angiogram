/* Passes calls on to Direct3D 11 on Windows. A program that is linked with its libraries doesn't start on a computer without
   them, so they're only looked for while it runs, and Blood can't call an address that it finds then. `dx_find` in
   src/dx.blood fills the table here. Until then its two functions only answer E_NOTIMPL.

   Addresses are numbers here, as they are in Blood. */

/* Blood lets no package that it fetches include files from elsewhere, so these come from the compiler itself. */
typedef __INT32_TYPE__ int32_t;
typedef __UINT64_TYPE__ at;

/* For each function its name, and then its address. A 0 ends the table. */
struct row { const void *what; void (*call)(void); };
static struct row found[] = { { "D3D11CreateDevice", 0 }, { "CreateDXGIFactory1", 0 }, { 0, 0 } };

at angiogram_dx_table(void) { return (at)found; }

int32_t angiogram_D3D11CreateDevice(at a, at b, at c, at d, at e, at f, at g, at h, at i, at j) {
    int32_t (*call)(at, at, at, at, at, at, at, at, at, at) = (int32_t (*)(at, at, at, at, at, at, at, at, at, at))found[0].call;
    return call ? call(a, b, c, d, e, f, g, h, i, j) : (int32_t)0x80004001;
}

int32_t angiogram_CreateDXGIFactory1(at a, at b) {
    int32_t (*call)(at, at) = (int32_t (*)(at, at))found[1].call;
    return call ? call(a, b) : (int32_t)0x80004001;
}

/* All else belongs to an object, which begins with the address of a list of its functions. `place` is which one of them. On x86-64
   and ARM64, Windows hands over whole numbers and addresses alike, whatever their size, and whoever is called takes as many as it
   wants. None of those that are called here takes anything else. */
int32_t angiogram_dx_call(at object, at place, at a, at b, at c, at d, at e, at f, at g, at h) {
    int32_t (**all)(at, at, at, at, at, at, at, at, at) = *(int32_t (***)(at, at, at, at, at, at, at, at, at))object;
    return all[place](object, a, b, c, d, e, f, g, h);
}
