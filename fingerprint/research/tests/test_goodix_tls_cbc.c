/* Firmware 14108 tunnel: TLS_PSK_WITH_AES_128_CBC_SHA256 without an identity
 * hint. No sensor and no real key is used. */
#include "../../driver/goodix51a0/goodix_tls.h"

#include <assert.h>
#include <pthread.h>
#include <signal.h>
#include <stdio.h>
#include <string.h>
#include <sys/socket.h>
#include <unistd.h>

#include <openssl/ssl.h>

#define TEST_PSK_LEN 48
#define TEST_PAYLOAD_LEN 10600
#define CBC "PSK-AES128-CBC-SHA256"
#define GCM "PSK-AES128-GCM-SHA256"

typedef struct {
    int fd;
    const char *cipher;
    guint8 psk[TEST_PSK_LEN];
    guint8 payload[TEST_PAYLOAD_LEN];
    int hint_seen;
    int connected;
} ClientCtx;

static int transport_send(gpointer user, const guint8 *buf, gsize len)
{
    ssize_t n = write(*(int *) user, buf, len);
    return n > 0 ? (int) n : -1;
}

static int transport_recv(gpointer user, guint8 *buf, gsize cap)
{
    ssize_t n = read(*(int *) user, buf, cap);
    return n > 0 ? (int) n : -1;
}

static unsigned int client_psk_cb(SSL *ssl, const char *hint,
                                  char *identity, unsigned int max_identity_len,
                                  unsigned char *psk, unsigned int max_psk_len)
{
    ClientCtx *c = SSL_get_app_data(ssl);
    const char *id = "Client_identity";

    c->hint_seen = hint != NULL;
    if (strlen(id) + 1 > max_identity_len || TEST_PSK_LEN > max_psk_len)
        return 0;
    strcpy(identity, id);
    memcpy(psk, c->psk, TEST_PSK_LEN);
    return TEST_PSK_LEN;
}

static void *client_main(void *arg)
{
    ClientCtx *c = arg;
    SSL_CTX *ctx = SSL_CTX_new(TLS_client_method());
    SSL *ssl;

    assert(ctx != NULL);
    SSL_CTX_set_min_proto_version(ctx, TLS1_2_VERSION);
    SSL_CTX_set_max_proto_version(ctx, TLS1_2_VERSION);
    /* The sensor uses the classic MAC-then-encrypt record. */
    SSL_CTX_set_options(ctx, SSL_OP_NO_ENCRYPT_THEN_MAC);
    assert(SSL_CTX_set_cipher_list(ctx, c->cipher) == 1);
    SSL_CTX_set_psk_client_callback(ctx, client_psk_cb);
    ssl = SSL_new(ctx);
    assert(ssl != NULL);
    SSL_set_app_data(ssl, c);
    SSL_set_fd(ssl, c->fd);
    if (SSL_connect(ssl) == 1) {
        c->connected = 1;
        assert(SSL_write(ssl, c->payload, TEST_PAYLOAD_LEN) == TEST_PAYLOAD_LEN);
        assert(SSL_write(ssl, c->payload, 1) == 1);
    }
    SSL_free(ssl);
    SSL_CTX_free(ctx);
    shutdown(c->fd, SHUT_WR);
    return NULL;
}

static gsize read_record(int fd, guint8 *raw, gsize cap)
{
    gsize have = 0, want = 5;

    while (have < want) {
        ssize_t n = read(fd, raw + have, want - have);
        assert(n > 0);
        have += (gsize) n;
        if (have == 5) {
            want = 5 + (((gsize) raw[3] << 8) | raw[4]);
            assert(want <= cap);
        }
    }
    return have;
}

static void handshake(gboolean fw_14108, const char *cipher, gboolean expect_ok)
{
    int fds[2];
    pthread_t thread;
    ClientCtx client = { .cipher = cipher };
    GxTls *server;
    g_autoptr(GError) error = NULL;
    gboolean ok;

    assert(socketpair(AF_UNIX, SOCK_STREAM, 0, fds) == 0);
    client.fd = fds[1];
    for (size_t i = 0; i < TEST_PSK_LEN; i++) client.psk[i] = (guint8) (0x31 + i);
    for (size_t i = 0; i < TEST_PAYLOAD_LEN; i++) client.payload[i] = (guint8) (i * 17u + 3u);
    server = gx_tls_new(client.psk, TEST_PSK_LEN, "Client_identity", fw_14108,
                        transport_send, transport_recv, &fds[0]);
    assert(server != NULL);
    assert(pthread_create(&thread, NULL, client_main, &client) == 0);
    ok = gx_tls_handshake_run(server, &error);
    assert(ok == expect_ok);

    if (ok) {
        guint8 raw[TEST_PAYLOAD_LEN + 128], bad[sizeof raw], plain[TEST_PAYLOAD_LEN + 32];
        gsize n;

        assert(strcmp(gx_tls_ciphersuite(server), cipher) == 0);
        n = read_record(fds[0], raw, sizeof raw);

        /* Changed IV, ciphertext and final block (padding), and a short record. */
        const gsize at[] = { 5, n / 2, n - 1 };
        for (size_t i = 0; i < G_N_ELEMENTS(at); i++) {
            memcpy(bad, raw, n);
            bad[at[i]] ^= 1;
            assert(gx_tls_decrypt_record(server, bad, n, plain, sizeof plain) == -1);
        }
        assert(gx_tls_decrypt_record(server, raw, n - 16, plain, sizeof plain) == -1);
        assert(gx_tls_decrypt_record(server, raw, n, plain, TEST_PAYLOAD_LEN - 1) == -1);

        /* Rejected records must not advance the sequence number. */
        assert(gx_tls_decrypt_record(server, raw, n, plain, sizeof plain) == TEST_PAYLOAD_LEN);
        assert(memcmp(plain, client.payload, TEST_PAYLOAD_LEN) == 0);
        /* A replayed record must fail. */
        assert(gx_tls_decrypt_record(server, raw, n, plain, sizeof plain) == -1);
        n = read_record(fds[0], raw, sizeof raw);
        assert(gx_tls_decrypt_record(server, raw, n, plain, sizeof plain) == 1);
    }
    shutdown(fds[0], SHUT_RDWR);
    assert(pthread_join(thread, NULL) == 0);
    assert(client.connected == expect_ok);
    if (ok)
        assert(!client.hint_seen);
    gx_tls_free(server);
    close(fds[0]);
    close(fds[1]);
}

int main(void)
{
    signal(SIGPIPE, SIG_IGN);
    handshake(TRUE, CBC, TRUE);
    /* Neither firmware may fall back to the other one's suite. */
    handshake(TRUE, GCM, FALSE);
    handshake(FALSE, CBC, FALSE);
    puts("test_goodix_tls_cbc: OK");
    return 0;
}
