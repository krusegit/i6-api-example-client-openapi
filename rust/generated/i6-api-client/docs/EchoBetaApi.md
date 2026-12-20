# \EchoBetaApi

All URIs are relative to *http://localhost*

Method | HTTP request | Description
------------- | ------------- | -------------
[**echo_beta_info**](EchoBetaApi.md#echo_beta_info) | **GET** /echo-beta/info | Identity and uptime of the serving instance
[**echo_beta_reverse**](EchoBetaApi.md#echo_beta_reverse) | **POST** /echo-beta/reverse | Reverse a text



## echo_beta_info

> models::EchoBetaInfoResponse echo_beta_info()
Identity and uptime of the serving instance

Reports the API name, version, instance id and uptime.

### Parameters

This endpoint does not need any parameter.

### Return type

[**models::EchoBetaInfoResponse**](EchoBetaInfoResponse.md)

### Authorization

No authorization required

### HTTP request headers

- **Content-Type**: Not defined
- **Accept**: application/json

[[Back to top]](#) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to Model list]](../README.md#documentation-for-models) [[Back to README]](../README.md)


## echo_beta_reverse

> models::EchoBetaReverseResponse echo_beta_reverse(echo_beta_reverse_request)
Reverse a text

Reverses `text` by Unicode scalar value, then uppercases it if `uppercase` is true; `tags` are echoed unchanged.

### Parameters


Name | Type | Description  | Required | Notes
------------- | ------------- | ------------- | ------------- | -------------
**echo_beta_reverse_request** | [**EchoBetaReverseRequest**](EchoBetaReverseRequest.md) |  | [required] |

### Return type

[**models::EchoBetaReverseResponse**](EchoBetaReverseResponse.md)

### Authorization

No authorization required

### HTTP request headers

- **Content-Type**: application/json
- **Accept**: application/json

[[Back to top]](#) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to Model list]](../README.md#documentation-for-models) [[Back to README]](../README.md)

