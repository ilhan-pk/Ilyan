// JNI bridge between the Ilyan Android app and llama.cpp.
// Derived from llama.cpp examples/llama.android (MIT licence), trimmed down and
// extended with chat templating, configurable sampling and a stop flag.
#include <android/log.h>
#include <jni.h>
#include <algorithm>
#include <atomic>
#include <cmath>
#include <cstring>
#include <string>
#include <vector>

#include "llama.h"
#include "common.h"

#define TAG "ilyan-llama"
#define LOGi(...) __android_log_print(ANDROID_LOG_INFO, TAG, __VA_ARGS__)
#define LOGe(...) __android_log_print(ANDROID_LOG_ERROR, TAG, __VA_ARGS__)

static std::string g_pending_chars;   // incomplete UTF-8 bytes
static std::string g_marker_hold;     // text that may still become a stop marker
static std::atomic<bool> g_stop{false};
static bool g_finished = false;

// ChatML end-of-turn markers and friends.  A GGUF may not list all of them as
// end-of-generation tokens, and a half-tokenized prompt can make the model spell
// them out as plain text, so stop on the text as well.
static const char * STOP_MARKERS[] = {
    "<|im_end|>",
    "<|im_start|>",
    "<|endoftext|>",
    "<|end_of_text|>",
    "<|eot_id|>",
    "<|end_of_turn|>",
    "<|END_OF_TURN_TOKEN|>",
    "<|end|>",
    "<|EOT|>",
    "<|eot|>",
    "</s>",
};

// Removes stop markers from a streamed piece.  Returns the text that is safe to
// show, sets [stop] when a marker was seen, and keeps a trailing partial marker
// for the next call so "<|im_en" + "d|>" is still caught.
static std::string filter_piece(const std::string & piece, bool & stop) {
    std::string buf = g_marker_hold + piece;
    g_marker_hold.clear();
    stop = false;

    size_t cut = std::string::npos;
    for (const char * marker : STOP_MARKERS) {
        const size_t pos = buf.find(marker);
        if (pos != std::string::npos && (cut == std::string::npos || pos < cut)) cut = pos;
    }
    if (cut != std::string::npos) {
        stop = true;
        buf.resize(cut);
        return buf;
    }

    size_t hold = 0;
    for (const char * marker : STOP_MARKERS) {
        const size_t marker_len = std::strlen(marker);
        const size_t longest = std::min(marker_len - 1, buf.size());
        for (size_t len = longest; len > hold; --len) {
            if (buf.compare(buf.size() - len, len, marker, len) == 0) {
                hold = len;
                break;
            }
        }
    }
    if (hold > 0) {
        g_marker_hold = buf.substr(buf.size() - hold);
        buf.resize(buf.size() - hold);
    }
    return buf;
}

static bool is_valid_utf8(const char * string) {
    if (!string) return true;
    const auto * bytes = reinterpret_cast<const unsigned char *>(string);
    while (*bytes != 0x00) {
        int num = 0;
        if ((*bytes & 0x80) == 0x00)      num = 1;
        else if ((*bytes & 0xE0) == 0xC0) num = 2;
        else if ((*bytes & 0xF0) == 0xE0) num = 3;
        else if ((*bytes & 0xF8) == 0xF0) num = 4;
        else return false;

        bytes += 1;
        for (int i = 1; i < num; ++i) {
            if ((*bytes & 0xC0) != 0x80) return false;
            bytes += 1;
        }
    }
    return true;
}

static void log_callback(ggml_log_level level, const char * fmt, void * data) {
    if (level == GGML_LOG_LEVEL_ERROR)      __android_log_print(ANDROID_LOG_ERROR, TAG, fmt, data);
    else if (level == GGML_LOG_LEVEL_INFO)  __android_log_print(ANDROID_LOG_INFO, TAG, fmt, data);
    else if (level == GGML_LOG_LEVEL_WARN)  __android_log_print(ANDROID_LOG_WARN, TAG, fmt, data);
    else                                    __android_log_print(ANDROID_LOG_DEFAULT, TAG, fmt, data);
}

extern "C" JNIEXPORT void JNICALL
Java_com_ilyan_llama_LLamaAndroid_backendInit(JNIEnv *, jobject) {
    llama_backend_init();
}

extern "C" JNIEXPORT void JNICALL
Java_com_ilyan_llama_LLamaAndroid_backendFree(JNIEnv *, jobject) {
    llama_backend_free();
}

extern "C" JNIEXPORT void JNICALL
Java_com_ilyan_llama_LLamaAndroid_logToAndroid(JNIEnv *, jobject) {
    llama_log_set(log_callback, nullptr);
}

extern "C" JNIEXPORT jstring JNICALL
Java_com_ilyan_llama_LLamaAndroid_systemInfo(JNIEnv * env, jobject) {
    return env->NewStringUTF(llama_print_system_info());
}

extern "C" JNIEXPORT jlong JNICALL
Java_com_ilyan_llama_LLamaAndroid_loadModel(JNIEnv * env, jobject, jstring jpath) {
    const auto * path = env->GetStringUTFChars(jpath, nullptr);
    LOGi("loading model %s", path);

    llama_model_params params = llama_model_default_params();
    params.n_gpu_layers = 0;
    params.use_mmap     = true;

    llama_model * model = llama_load_model_from_file(path, params);
    env->ReleaseStringUTFChars(jpath, path);

    if (!model) {
        LOGe("load_model failed");
        env->ThrowNew(env->FindClass("java/lang/IllegalStateException"), "Could not load that GGUF file");
        return 0;
    }
    return reinterpret_cast<jlong>(model);
}

extern "C" JNIEXPORT void JNICALL
Java_com_ilyan_llama_LLamaAndroid_freeModel(JNIEnv *, jobject, jlong model) {
    llama_free_model(reinterpret_cast<llama_model *>(model));
}

extern "C" JNIEXPORT jlong JNICALL
Java_com_ilyan_llama_LLamaAndroid_newContext(JNIEnv * env, jobject, jlong jmodel, jint nCtx, jint nThreads) {
    auto * model = reinterpret_cast<llama_model *>(jmodel);
    if (!model) {
        env->ThrowNew(env->FindClass("java/lang/IllegalArgumentException"), "model is null");
        return 0;
    }

    llama_context_params params = llama_context_default_params();
    params.n_ctx           = static_cast<uint32_t>(nCtx > 0 ? nCtx : 2048);
    params.n_batch         = 512;
    params.n_threads       = nThreads > 0 ? nThreads : 4;
    params.n_threads_batch = params.n_threads;

    LOGi("new context: n_ctx=%u threads=%d", params.n_ctx, params.n_threads);

    llama_context * ctx = llama_new_context_with_model(model, params);
    if (!ctx) {
        env->ThrowNew(env->FindClass("java/lang/IllegalStateException"), "Could not create a llama context");
        return 0;
    }
    return reinterpret_cast<jlong>(ctx);
}

extern "C" JNIEXPORT void JNICALL
Java_com_ilyan_llama_LLamaAndroid_freeContext(JNIEnv *, jobject, jlong ctx) {
    llama_free(reinterpret_cast<llama_context *>(ctx));
}

extern "C" JNIEXPORT jlong JNICALL
Java_com_ilyan_llama_LLamaAndroid_newBatch(JNIEnv *, jobject, jint nTokens) {
    auto * batch = new llama_batch{0, nullptr, nullptr, nullptr, nullptr, nullptr, nullptr};

    batch->token    = static_cast<llama_token *>(malloc(sizeof(llama_token) * nTokens));
    batch->pos      = static_cast<llama_pos *>(malloc(sizeof(llama_pos) * nTokens));
    batch->n_seq_id = static_cast<int32_t *>(malloc(sizeof(int32_t) * nTokens));
    batch->seq_id   = static_cast<llama_seq_id **>(malloc(sizeof(llama_seq_id *) * nTokens));
    for (int i = 0; i < nTokens; ++i) {
        batch->seq_id[i] = static_cast<llama_seq_id *>(malloc(sizeof(llama_seq_id)));
    }
    batch->logits = static_cast<int8_t *>(malloc(sizeof(int8_t) * nTokens));

    return reinterpret_cast<jlong>(batch);
}

extern "C" JNIEXPORT void JNICALL
Java_com_ilyan_llama_LLamaAndroid_freeBatch(JNIEnv *, jobject, jlong batch) {
    auto * b = reinterpret_cast<llama_batch *>(batch);
    llama_batch_free(*b);
    delete b;
}

extern "C" JNIEXPORT jlong JNICALL
Java_com_ilyan_llama_LLamaAndroid_newSampler(
        JNIEnv *, jobject, jlong jmodel, jfloat temp, jfloat topP, jint topK,
        jfloat repeatPenalty, jint repeatLastN, jlong seed, jfloat minP) {
    auto * model = reinterpret_cast<llama_model *>(jmodel);

    auto chainParams = llama_sampler_chain_default_params();
    chainParams.no_perf = true;
    llama_sampler * chain = llama_sampler_chain_init(chainParams);

    if (repeatPenalty > 1.0f) {
        llama_sampler_chain_add(chain, llama_sampler_init_penalties(
                llama_n_vocab(model),
                llama_token_eos(model),
                llama_token_nl(model),
                repeatLastN,
                repeatPenalty,
                0.0f,
                0.0f,
                true,
                false));
    }
    if (topK > 0) {
        llama_sampler_chain_add(chain, llama_sampler_init_top_k(topK));
    }
    llama_sampler_chain_add(chain, llama_sampler_init_top_p(topP, 1));
    if (minP > 0.0f) {
        llama_sampler_chain_add(chain, llama_sampler_init_min_p(minP, 1));
    }
    if (temp > 0.0f) {
        llama_sampler_chain_add(chain, llama_sampler_init_temp(temp));
    }
    llama_sampler_chain_add(chain, llama_sampler_init_dist(static_cast<uint32_t>(seed)));

    return reinterpret_cast<jlong>(chain);
}

extern "C" JNIEXPORT void JNICALL
Java_com_ilyan_llama_LLamaAndroid_freeSampler(JNIEnv *, jobject, jlong sampler) {
    llama_sampler_free(reinterpret_cast<llama_sampler *>(sampler));
}

// Applies the template stored in the GGUF (or the one passed in) to a chat.
extern "C" JNIEXPORT jstring JNICALL
Java_com_ilyan_llama_LLamaAndroid_applyTemplate(
        JNIEnv * env, jobject, jlong jmodel, jstring jtmpl,
        jobjectArray roles, jobjectArray contents, jboolean addAssistant) {
    auto * model = reinterpret_cast<llama_model *>(jmodel);
    if (!model) return env->NewStringUTF("");

    const jsize n = env->GetArrayLength(roles);
    std::vector<llama_chat_message> messages;
    std::vector<std::string> keep_roles;
    std::vector<std::string> keep_contents;
    messages.reserve(n);
    keep_roles.reserve(n);
    keep_contents.reserve(n);

    const char * tmpl = jtmpl ? env->GetStringUTFChars(jtmpl, nullptr) : nullptr;

    for (jsize i = 0; i < n; ++i) {
        auto jrole = static_cast<jstring>(env->GetObjectArrayElement(roles, i));
        auto jcontent = static_cast<jstring>(env->GetObjectArrayElement(contents, i));
        const char * role = env->GetStringUTFChars(jrole, nullptr);
        const char * content = env->GetStringUTFChars(jcontent, nullptr);
        keep_roles.emplace_back(role);
        keep_contents.emplace_back(content);
        messages.push_back(llama_chat_message{keep_roles.back().c_str(), keep_contents.back().c_str()});
        env->ReleaseStringUTFChars(jrole, role);
        env->ReleaseStringUTFChars(jcontent, content);
        env->DeleteLocalRef(jrole);
        env->DeleteLocalRef(jcontent);
    }

    int32_t needed = llama_chat_apply_template(model, tmpl, messages.data(), messages.size(),
                                              addAssistant, nullptr, 0);
    jstring result;
    if (needed <= 0) {
        result = env->NewStringUTF("");
    } else {
        std::vector<char> buf(needed + 1, 0);
        llama_chat_apply_template(model, tmpl, messages.data(), messages.size(),
                                  addAssistant, buf.data(), needed + 1);
        result = env->NewStringUTF(buf.data());
    }

    if (tmpl) env->ReleaseStringUTFChars(jtmpl, tmpl);
    return result;
}

extern "C" JNIEXPORT void JNICALL
Java_com_ilyan_llama_LLamaAndroid_requestStop(JNIEnv *, jobject) {
    g_stop.store(true);
}

extern "C" JNIEXPORT jint JNICALL
Java_com_ilyan_llama_LLamaAndroid_completionInit(
        JNIEnv * env, jobject, jlong contextPtr, jlong batchPtr, jstring jtext, jint maxTokens) {
    g_pending_chars.clear();
    g_marker_hold.clear();
    g_finished = false;
    g_stop.store(false);

    auto * context = reinterpret_cast<llama_context *>(contextPtr);
    auto * batch   = reinterpret_cast<llama_batch *>(batchPtr);

    // The chat template already contains every control token, so don't add a
    // BOS -- but do parse the special tokens, otherwise ChatML prompts reach
    // the model as literal "<|im_start|>" text and it never learns to stop.
    const auto * text = env->GetStringUTFChars(jtext, nullptr);
    const auto tokens = common_tokenize(context, text, false, true);
    env->ReleaseStringUTFChars(jtext, text);

    const int n_ctx = static_cast<int>(llama_n_ctx(context));
    const int keep  = std::max(8, n_ctx - maxTokens - 8);

    std::vector<llama_token> prompt(tokens.begin(), tokens.end());
    if (static_cast<int>(prompt.size()) > keep) {
        LOGi("prompt too long (%zu tokens), keeping the last %d", prompt.size(), keep);
        prompt.erase(prompt.begin(), prompt.end() - keep);
    }

    llama_kv_cache_clear(context);

    // A prompt is usually longer than one batch, so feed it in chunks and ask
    // for logits only on the very last token.
    const size_t n_batch = std::max<size_t>(1, static_cast<size_t>(llama_n_batch(context)));
    for (size_t start = 0; start < prompt.size(); start += n_batch) {
        const size_t end = std::min(prompt.size(), start + n_batch);
        common_batch_clear(*batch);
        for (size_t i = start; i < end; ++i) {
            common_batch_add(*batch, prompt[i], static_cast<llama_pos>(i), {0},
                             i + 1 == prompt.size());
        }
        if (llama_decode(context, *batch) != 0) {
            LOGe("llama_decode failed on prompt chunk %zu", start / n_batch);
            return -1;
        }
    }
    return static_cast<jint>(prompt.size());
}

extern "C" JNIEXPORT jstring JNICALL
Java_com_ilyan_llama_LLamaAndroid_completionLoop(
        JNIEnv * env, jobject, jlong contextPtr, jlong batchPtr, jlong samplerPtr,
        jint maxTokens, jint nCur) {
    if (g_stop.load() || g_finished) return nullptr;

    auto * context = reinterpret_cast<llama_context *>(contextPtr);
    auto * batch   = reinterpret_cast<llama_batch *>(batchPtr);
    auto * sampler = reinterpret_cast<llama_sampler *>(samplerPtr);
    auto * model   = llama_get_model(context);

    const llama_token id = llama_sampler_sample(sampler, context, -1);
    llama_sampler_accept(sampler, id);

    if (llama_token_is_eog(model, id) || nCur >= maxTokens) {
        return nullptr;
    }

    bool stop = false;
    const std::string text = filter_piece(common_token_to_piece(context, id), stop);
    if (stop) {
        LOGi("stop marker reached, ending the reply");
        g_finished = true;
    }
    g_pending_chars += text;

    jstring piece;
    if (is_valid_utf8(g_pending_chars.c_str())) {
        piece = env->NewStringUTF(g_pending_chars.c_str());
        g_pending_chars.clear();
    } else {
        piece = env->NewStringUTF("");
    }

    // A stop marker ends the reply; the token that carried it is not decoded.
    if (stop) return piece;

    common_batch_clear(*batch);
    common_batch_add(*batch, id, static_cast<llama_pos>(nCur), {0}, true);
    if (llama_decode(context, *batch) != 0) {
        LOGe("llama_decode failed while generating");
        return nullptr;
    }

    return piece;
}

extern "C" JNIEXPORT void JNICALL
Java_com_ilyan_llama_LLamaAndroid_kvCacheClear(JNIEnv *, jobject, jlong contextPtr) {
    llama_kv_cache_clear(reinterpret_cast<llama_context *>(contextPtr));
}
