/* Export a 2x2 PNG sprite sheet to four native-endian RGB565 LCD frames.
 * Build: cc -O2 convert_sheet.c -lpng -o convert_sheet
 * Run from this directory: ./convert_sheet expressions_source.png
 */
#include <png.h>
#include <stdio.h>
#include <stdlib.h>

int main(int argc, char **argv) {
    if (argc != 2) return 1;
    png_image img = {0};
    img.version = PNG_IMAGE_VERSION;
    if (!png_image_begin_read_from_file(&img, argv[1])) return 2;
    img.format = PNG_FORMAT_RGB;
    unsigned char *rgb = malloc(PNG_IMAGE_SIZE(img));
    if (!rgb || !png_image_finish_read(&img, NULL, rgb, 0, NULL)) return 3;
    const char *names[] = {"happy.rgb565", "surprised.rgb565", "sleepy.rgb565", "crying.rgb565"};
    for (int frame = 0; frame < 4; ++frame) {
        FILE *out = fopen(names[frame], "wb");
        if (!out) return 4;
        for (int y = 0; y < 240; ++y) for (int x = 0; x < 320; ++x) {
            unsigned sx = (frame % 2) * (img.width / 2) + (unsigned)x * (img.width / 2) / 320;
            unsigned sy = (frame / 2) * (img.height / 2) + (unsigned)y * (img.height / 2) / 240;
            unsigned char *p = rgb + (sy * img.width + sx) * 3;
            unsigned v = ((p[0] >> 3) << 11) | ((p[1] >> 2) << 5) | (p[2] >> 3);
            fputc(v & 255, out); fputc(v >> 8, out);
        }
        fclose(out);
    }
    free(rgb);
    png_image_free(&img);
    return 0;
}
