#include <stdio.h>
#include <stdlib.h>
#include <hw/inout.h>
#include <pthread.h>
static pthread_mutex_t m;
const struct sigevent *isr_handler(void *area, int id) {
    printf("interrupt!\n");
    void *p = malloc(64); (void)p;
    return NULL;
}
int main(void) {
    pthread_mutex_init(&m, NULL);
    out32(0x378, 0xFF);
    while (1) ;
    return 0;
}
