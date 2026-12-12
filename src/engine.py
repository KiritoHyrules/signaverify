# I1 — implementar según contracts/COMMON.md. Stubs deliberados: no son motor.
def audit_dataset(root, config):
    raise NotImplementedError("A01 pendiente: auditoría CEDAR")
def preprocess_image(path_or_array, config):
    raise NotImplementedError("A02 pendiente: preprocesamiento")
def extract_descriptors(binary_array, config):
    raise NotImplementedError("A02 pendiente: descriptores")
def compare_pair(query_desc, ref_desc, config):
    raise NotImplementedError("A03 pendiente: similitud")
def build_query_features(root, images_df, split_df, config, partition):
    raise NotImplementedError("A03 pendiente: features")
def fit_model(train_df, config):
    raise NotImplementedError("A04 pendiente: modelo")
def score_queries(query_df, model_dict, config):
    raise NotImplementedError("A04 pendiente: scoring")
def verify_claim(query_array, reference_arrays, model_dict, config):
    raise NotImplementedError("A04 pendiente: inferencia")
