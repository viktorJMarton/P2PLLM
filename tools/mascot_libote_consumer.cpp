// Synthetic, single-process link smoke. Does not generate or exchange OTs.
#include <cstdio>

#include <cryptoTools/Crypto/SodiumCurve.h>
#include <libOTe/TwoChooseOne/Silent/SilentOtExtReceiver.h>
#include <libOTe/TwoChooseOne/Silent/SilentOtExtSender.h>
#include <libOTe/TwoChooseOne/SoftSpokenOT/SoftSpokenMalOtExt.h>

int main()
{
    using namespace osuCrypto;
    const SilentOtExtSender silent_sender;
    const SilentOtExtReceiver silent_receiver;
    const SoftSpokenMalOtSender soft_sender{2};
    const SoftSpokenMalOtReceiver soft_receiver{2};
    const auto silent_count = silent_sender.baseOtCount();
    const auto soft_count = soft_sender.baseOtCount();
    if (silent_count == 0 || silent_count != silent_receiver.baseOtCount() ||
        soft_count == 0 || soft_count != soft_receiver.baseOtCount())
        return 1;

    if (sodium_init() < 0)
        return 2;
    const Sodium::Prime25519 one{1};
    const Sodium::Prime25519 two{2};
    const auto base = Sodium::Rist25519::mulGenerator(one);
    if (!(base + base == Sodium::Rist25519::mulGenerator(two)))
        return 3;
    std::puts("LIBOTE_CONSUMER_OK");
}
